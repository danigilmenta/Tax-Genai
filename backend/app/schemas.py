from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None
    user_id: Optional[int] = None

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters long.")

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Tax Profile Schemas
class TaxProfileBase(BaseModel):
    assessment_year: str = "AY 2026-27"
    age_group: str = "under_60"
    gross_salary: float = 0.0
    hra_received: float = 0.0
    rent_paid: float = 0.0
    metro_city: bool = False
    other_income: float = 0.0
    sec_80c: float = 0.0
    sec_80d: float = 0.0
    sec_80ccd_1b: float = 0.0
    sec_80ccd_2: float = 0.0
    sec_24b: float = 0.0
    other_deductions: float = 0.0

class TaxProfileUpdate(BaseModel):
    assessment_year: Optional[str] = None
    age_group: Optional[str] = None
    gross_salary: Optional[float] = None
    hra_received: Optional[float] = None
    rent_paid: Optional[float] = None
    metro_city: Optional[bool] = None
    other_income: Optional[float] = None
    sec_80c: Optional[float] = None
    sec_80d: Optional[float] = None
    sec_80ccd_1b: Optional[float] = None
    sec_80ccd_2: Optional[float] = None
    sec_24b: Optional[float] = None
    other_deductions: Optional[float] = None

class TaxProfileResponse(TaxProfileBase):
    id: int
    user_id: int
    updated_at: datetime

    class Config:
        from_attributes = True

# Chat Schemas
class ChatMessageBase(BaseModel):
    role: str
    content: str

class ChatMessageCreate(ChatMessageBase):
    pass

class ChatMessageResponse(ChatMessageBase):
    id: int
    session_id: str
    created_at: datetime

    class Config:
        from_attributes = True

class ChatSessionBase(BaseModel):
    title: str = "New Conversation"

class ChatSessionCreate(BaseModel):
    title: Optional[str] = "New Conversation"

class ChatSessionResponse(BaseModel):
    id: str
    user_id: int
    title: str
    created_at: datetime
    messages: List[ChatMessageResponse] = []

    class Config:
        from_attributes = True

# Tax Calculation Output Schemas
class SlabsBreakdown(BaseModel):
    slab: str
    rate: str
    taxable_amount: float
    tax_amount: float

class RegimeCalculation(BaseModel):
    gross_income: float
    standard_deduction: float
    exemptions_and_deductions: float
    taxable_income: float
    raw_tax: float
    rebate_87a: float
    marginal_relief: float
    cess: float
    total_tax: float
    slabs: List[SlabsBreakdown]

class TaxCalculationResponse(BaseModel):
    user_profile: TaxProfileBase
    old_regime: RegimeCalculation
    new_regime: RegimeCalculation
    hra_exemption: float
    recommended_regime: str
    difference: float

# Chat Request / Response Schemas
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="Chat message must be between 1 and 2000 characters.")

class ChatResponse(BaseModel):
    message: str
    next_agent: str
    user_profile: Optional[Dict[str, Any]] = None
    tax_calculations: Optional[Dict[str, Any]] = None
    recommendations: Optional[List[Dict[str, Any]]] = None
    report_url: Optional[str] = None
