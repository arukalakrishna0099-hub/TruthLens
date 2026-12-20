"""Pydantic request/response schemas (input validation lives here)."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

CATEGORIES = ["Politics", "Health", "Science", "Business", "Technology", "Sports",
              "Entertainment", "World", "Other", "Uncategorised"]


def _strip(v: str) -> str:
    return v.strip() if isinstance(v, str) else v


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    _s = field_validator("name", mode="before")(_strip)

    @field_validator("password")
    @classmethod
    def _bcrypt_limit(cls, v):
        if len(v.encode()) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    name: str
    email: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AnalyzeIn(BaseModel):
    headline: str = Field(min_length=5, max_length=500)
    article_text: str = Field(default="", max_length=50_000)
    category: str = "Uncategorised"

    _s = field_validator("headline", "article_text", mode="before")(_strip)

    @field_validator("category")
    @classmethod
    def _cat(cls, v):
        if v not in CATEGORIES:
            raise ValueError(f"category must be one of {CATEGORIES}")
        return v


class CompareIn(BaseModel):
    headline: str = Field(min_length=5, max_length=500)
    article_text: str = Field(min_length=30, max_length=50_000)
    _s = field_validator("headline", "article_text", mode="before")(_strip)


class ClaimIn(BaseModel):
    claim: str = Field(min_length=10, max_length=3000)
    _s = field_validator("claim", mode="before")(_strip)


class AnalysisSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    analysis_id: int
    headline: str
    predicted_class: str
    risk_level: str
    confidence_score: float
    category: str
    created_at: datetime


class AnalysisDetail(AnalysisSummary):
    article_text: str
    explanation: str
    fake_probability: float
    model_version: str
    suspicious_phrases: list[str]
    result_json: dict[str, Any]


class HistoryPage(BaseModel):
    items: list[AnalysisSummary]
    total: int
    page: int
    page_size: int
