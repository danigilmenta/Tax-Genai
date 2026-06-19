from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    tax_profile = relationship("TaxProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")

class TaxProfile(Base):
    __tablename__ = "tax_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    assessment_year = Column(String, default="AY 2026-27")
    age_group = Column(String, default="under_60")  # under_60, senior (60-80), super_senior (80+)
    
    # Incomes
    gross_salary = Column(Float, default=0.0)
    hra_received = Column(Float, default=0.0)
    rent_paid = Column(Float, default=0.0)
    metro_city = Column(Boolean, default=False)
    other_income = Column(Float, default=0.0)
    
    # Deductions (mostly for Old regime, standard deductions handled by calculator)
    sec_80c = Column(Float, default=0.0)        # PPF, ELSS, EPF, LIC (Limit: 1.5L)
    sec_80d = Column(Float, default=0.0)        # Health insurance (Limit: 25k/50k)
    sec_80ccd_1b = Column(Float, default=0.0)   # NPS Employee additional (Limit: 50k)
    sec_80ccd_2 = Column(Float, default=0.0)    # NPS Employer contribution (10% or 14% of basic)
    sec_24b = Column(Float, default=0.0)        # Home loan interest self-occupied (Limit: 2L)
    other_deductions = Column(Float, default=0.0)
    
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="tax_profile")

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String, primary_key=True, index=True)  # UUID string
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    title = Column(String, default="New Conversation")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    session = relationship("ChatSession", back_populates="messages")
