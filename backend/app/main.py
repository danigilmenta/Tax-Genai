import os
import shutil
import logging
import uuid
from datetime import timedelta
from typing import List, Optional

from pydantic import BaseModel as PydanticBaseModel

from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from app.config import settings
from app.database import get_db, engine, Base
from app.models import User, TaxProfile, ChatSession, ChatMessage
from app.schemas import (
    UserCreate, UserResponse, Token,
    TaxProfileResponse, TaxProfileUpdate,
    ChatSessionResponse, ChatMessageResponse, ChatRequest, ChatResponse,
    TaxCalculationResponse
)
from app.security import verify_password, get_password_hash, create_access_token, decode_access_token
from app.agents import run_agent_workflow
from app.utils.pdf_parser import parse_tax_document
from app.utils.tax_calculator import calculate_tax as run_calc
from app.RAG import initialize_rag
from app.utils.observability import (
    check_observability_health,
    submit_langsmith_feedback,
    setup_observability_logging
)

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
setup_observability_logging()
logger = logging.getLogger("app.main")

# Create database tables
Base.metadata.create_all(bind=engine)

# Create static directories
os.makedirs("static/reports", exist_ok=True)
os.makedirs("static/uploads", exist_ok=True)

# ==========================================
# RATE LIMITING UTILITIES
# ==========================================
import time
from collections import defaultdict
from fastapi import Request

class RateLimiter:
    """Simple in-memory sliding window rate limiter."""
    def __init__(self, requests_limit: int, window_seconds: int):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        self.history = defaultdict(list)

    def check_limit(self, client_ip: str) -> bool:
        now = time.time()
        # Filter out timestamps older than the window
        self.history[client_ip] = [t for t in self.history[client_ip] if now - t < self.window_seconds]
        if len(self.history[client_ip]) >= self.requests_limit:
            return False
        self.history[client_ip].append(now)
        return True

chat_rate_limiter = RateLimiter(requests_limit=60, window_seconds=60)
upload_rate_limiter = RateLimiter(requests_limit=10, window_seconds=60)

def rate_limit_chat(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    if not chat_rate_limiter.check_limit(client_ip):
        logger.warning(f"Rate limit exceeded for IP {client_ip} on chat message endpoint.")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many chat messages. Please try again in a minute."
        )

def rate_limit_upload(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    if not upload_rate_limiter.check_limit(client_ip):
        logger.warning(f"Rate limit exceeded for IP {client_ip} on upload endpoint.")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many upload requests. Please try again in a minute."
        )

app = FastAPI(
    title="AI Tax Advisor API",
    description="AI-powered Tax Planning Advisor for India using LangGraph & RAG",
    version="1.0.0"
)

# CORS configuration
origins = ["http://localhost:3000", "http://localhost:3001"]
env_origins = os.environ.get("ALLOWED_ORIGINS")
if env_origins:
    origins.extend([o.strip() for o in env_origins.split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder
app.mount("/static", StaticFiles(directory="static"), name="static")

# ==========================================
# GLOBAL EXCEPTION HANDLERS
# ==========================================

@app.exception_handler(SQLAlchemyError)
def sqlalchemy_exception_handler(request, exc: SQLAlchemyError):
    logger.error(f"Database error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "A database error occurred. Please try again later."}
    )

@app.exception_handler(RequestValidationError)
def validation_exception_handler(request, exc: RequestValidationError):
    logger.error(f"Validation error: {exc.errors()}", exc_info=True)
    errors = []
    for error in exc.errors():
        loc = " -> ".join(str(l) for l in error.get("loc", []))
        msg = error.get("msg", "Invalid value")
        errors.append(f"{loc}: {msg}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "; ".join(errors)}
    )

@app.exception_handler(Exception)
def general_exception_handler(request, exc: Exception):
    logger.error(f"Unhandled system error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please check system logs."}
    )

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# Startup event
@app.on_event("startup")
def on_startup():
    logger.info("Starting up backend...")
    # Initialize RAG Database and load seeds
    try:
        initialize_rag()
        logger.info("RAG system initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize RAG system: {e}")

# Helper: Get current authenticated user
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    email: str = payload.get("sub")
    user_id: int = payload.get("user_id")
    if email is None or user_id is None:
        raise credentials_exception
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

# ==========================================
# AUTHENTICATION ENDPOINTS
# ==========================================

@app.post("/api/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user_in.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_pw = get_password_hash(user_in.password)
    new_user = User(email=user_in.email, hashed_password=hashed_pw, full_name=user_in.full_name)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Create empty tax profile for user
    profile = TaxProfile(user_id=new_user.id)
    db.add(profile)
    db.commit()
    
    return new_user

@app.post("/api/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id},
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# ==========================================
# TAX PROFILE ENDPOINTS
# ==========================================

@app.get("/api/profile", response_model=TaxProfileResponse)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(TaxProfile).filter(TaxProfile.user_id == current_user.id).first()
    if not profile:
        profile = TaxProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile

@app.put("/api/profile", response_model=TaxProfileResponse)
def update_profile(
    profile_in: TaxProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(TaxProfile).filter(TaxProfile.user_id == current_user.id).first()
    if not profile:
        profile = TaxProfile(user_id=current_user.id)
        db.add(profile)
        
    update_data = profile_in.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(profile, key, value)
        
    db.commit()
    db.refresh(profile)
    return profile

@app.get("/api/profile/calculate", response_model=TaxCalculationResponse)
def calculate_my_tax(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(TaxProfile).filter(TaxProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Tax profile not found. Please initialize details.")
        
    # Serialize profile columns to dictionary
    profile_dict = {}
    for col in profile.__table__.columns:
        if col.name not in ("id", "user_id", "updated_at"):
            profile_dict[col.name] = getattr(profile, col.name)
            
    try:
        results = run_calc(profile_dict)
        return results
    except Exception as e:
        logger.error(f"Manual tax calculation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")

# ==========================================
# FILE UPLOAD & PDF PROCESSING
# ==========================================

@app.post("/api/profile/upload", dependencies=[Depends(rate_limit_upload)])
def upload_tax_document(
    session_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Security: Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    # Write to local static/uploads
    filename = f"{uuid.uuid4()}{ext}"
    filepath = os.path.join("static", "uploads", filename)
    
    try:
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to save uploaded file: {e}")
        raise HTTPException(status_code=500, detail="Error uploading file.")
        
    # Parse PDF fields
    parsed_data = parse_tax_document(filepath)
    if not parsed_data:
        raise HTTPException(status_code=422, detail="No tax parameters could be extracted from this document.")
        
    # Trigger multi-agent flow with the parsed data
    # Create session if not exists
    actual_session_id = f"default_{current_user.id}" if session_id == "default" else session_id
    session = db.query(ChatSession).filter(ChatSession.id == actual_session_id, ChatSession.user_id == current_user.id).first()
    if not session:
        session = ChatSession(id=actual_session_id, user_id=current_user.id, title="Document Upload Session")
        db.add(session)
        db.commit()
        
    # Log upload action as a system note
    upload_msg = f"[System Note: User uploaded file '{file.filename}' which was successfully parsed.]"
    db_message = ChatMessage(session_id=actual_session_id, role="user", content=upload_msg)
    db.add(db_message)
    db.commit()
    
    # Run Agent workflow to merge data and respond in chat
    # Construct history
    history = []
    past_messages = db.query(ChatMessage).filter(ChatMessage.session_id == actual_session_id).order_by(ChatMessage.created_at.asc()).all()
    for m in past_messages:
        if m.role == "user":
            history.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            history.append(AIMessage(content=m.content))
        else:
            history.append(SystemMessage(content=m.content))
            
    try:
        agent_result = run_agent_workflow(
            messages=history,
            user_id=current_user.id,
            session_id=actual_session_id,
            parsed_doc_data=parsed_data
        )
        
        # Save agent outputs in DB
        agent_responses = []
        for msg in agent_result.get("messages", []):
            if isinstance(msg, AIMessage) and msg.content not in [h.content for h in history]:
                # Save to DB
                new_msg = ChatMessage(session_id=actual_session_id, role="assistant", content=msg.content)
                db.add(new_msg)
                agent_responses.append(msg.content)
        db.commit()
        
        return {
            "parsed_fields": parsed_data,
            "agent_message": agent_responses[-1] if agent_responses else "Document parsed. Profile updated."
        }
    except Exception as e:
        logger.error(f"Failed agent workflow after document upload: {e}")
        # Save at least the raw extraction
        profile = db.query(TaxProfile).filter(TaxProfile.user_id == current_user.id).first()
        for k, v in parsed_data.items():
            setattr(profile, k, v)
        db.commit()
        return {
            "parsed_fields": parsed_data,
            "agent_message": "Document parsed and profile updated directly (agent workflow errored)."
        }

# ==========================================
# CHAT SESSION ENDPOINTS
# ==========================================

@app.get("/api/chat/sessions", response_model=List[ChatSessionResponse])
def get_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(ChatSession).filter(ChatSession.user_id == current_user.id).order_by(ChatSession.created_at.desc()).all()

@app.post("/api/chat/sessions", response_model=ChatSessionResponse)
def create_session(session_id: Optional[str] = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sid = session_id or str(uuid.uuid4())
    if sid == "default":
        sid = f"default_{current_user.id}"
    existing = db.query(ChatSession).filter(ChatSession.id == sid).first()
    if existing:
        return existing
        
    session = ChatSession(id=sid, user_id=current_user.id, title="New Conversation")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

@app.get("/api/chat/sessions/{session_id}", response_model=ChatSessionResponse)
def get_session(session_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sid = f"default_{current_user.id}" if session_id == "default" else session_id
    session = db.query(ChatSession).filter(ChatSession.id == sid, ChatSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return session

@app.post("/api/chat/sessions/{session_id}/message", response_model=ChatResponse, dependencies=[Depends(rate_limit_chat)])
def send_chat_message(
    session_id: str,
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sid = f"default_{current_user.id}" if session_id == "default" else session_id
    # Verify session
    session = db.query(ChatSession).filter(ChatSession.id == sid, ChatSession.user_id == current_user.id).first()
    if not session:
        # Create dynamically if missing
        session = ChatSession(id=sid, user_id=current_user.id, title="Tax Discussion")
        db.add(session)
        db.commit()
        db.refresh(session)
        
    # Save user message
    user_msg = ChatMessage(session_id=sid, role="user", content=request.message)
    db.add(user_msg)
    db.commit()
    
    # Update session title if default
    if session.title == "New Conversation" or session.title == "Tax Discussion":
        summary_title = request.message[:30] + "..." if len(request.message) > 30 else request.message
        session.title = summary_title
        db.commit()
        
    # Fetch conversation history
    past_messages = db.query(ChatMessage).filter(ChatMessage.session_id == sid).order_by(ChatMessage.created_at.asc()).all()
    history = []
    for m in past_messages:
        if m.role == "user":
            history.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            history.append(AIMessage(content=m.content))
        else:
            history.append(SystemMessage(content=m.content))
            
    # Execute graph
    result = run_agent_workflow(
        messages=history,
        user_id=current_user.id,
        session_id=sid
    )
    
    # Save any new AIMessages that are not already in history
    agent_responses = []
    # Identify new messages added by the workflow
    current_contents = [h.content for h in history]
    for msg in result.get("messages", []):
        if isinstance(msg, AIMessage) and msg.content not in current_contents:
            db_msg = ChatMessage(session_id=sid, role="assistant", content=msg.content)
            db.add(db_msg)
            agent_responses.append(msg.content)
            
    db.commit()
    
    # Combine agent replies
    combined_response = "\n\n".join(agent_responses) if agent_responses else "I've processed your request."
    
    return ChatResponse(
        message=combined_response,
        next_agent=result.get("next_agent", "respond"),
        user_profile=result.get("user_profile"),
        tax_calculations=result.get("tax_calculations"),
        recommendations=result.get("recommendations"),
        report_url=result.get("report_url") or None
    )

# ==========================================
# HEALTH CHECK & OBSERVABILITY ENDPOINTS
# ==========================================

@app.get("/api/health")
def health_check():
    """System health check including LangSmith observability status."""
    obs_health = check_observability_health()
    return {
        "status": "healthy",
        "service": "ai-tax-advisor-india",
        "version": "1.0.0",
        "observability": obs_health,
    }

class FeedbackRequest(PydanticBaseModel):
    run_id: str
    score: float  # 0.0 to 1.0
    feedback_key: str = "user_rating"
    comment: str = ""

@app.post("/api/feedback")
def submit_feedback(
    feedback: FeedbackRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Submit user feedback for a specific AI response trace.
    This data flows into LangSmith for evaluation and quality monitoring.
    """
    success = submit_langsmith_feedback(
        run_id=feedback.run_id,
        score=feedback.score,
        feedback_key=feedback.feedback_key,
        comment=feedback.comment,
    )
    if success:
        return {"status": "submitted", "message": "Feedback recorded in LangSmith."}
    else:
        return {"status": "skipped", "message": "Feedback could not be submitted (tracing may be disabled)."}
