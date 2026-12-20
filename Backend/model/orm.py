"""Database tables (the five required by the project spec, plus a few extra columns)."""
from datetime import datetime, timezone

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.db import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    analyses = relationship("NewsAnalysis", cascade="all, delete-orphan", back_populates="user")


class NewsAnalysis(Base):
    __tablename__ = "news_analysis"
    analysis_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    headline: Mapped[str] = mapped_column(String(500))
    article_text: Mapped[str] = mapped_column(Text, default="")
    predicted_class: Mapped[str] = mapped_column(String(10))
    risk_level: Mapped[str] = mapped_column(String(20), index=True)
    confidence_score: Mapped[float] = mapped_column(Float)
    explanation: Mapped[str] = mapped_column(Text)
    # extras needed by history / analytics / reports
    fake_probability: Mapped[float] = mapped_column(Float, default=0.0)
    category: Mapped[str] = mapped_column(String(40), default="Uncategorised", index=True)
    model_version: Mapped[str] = mapped_column(String(80), default="")
    suspicious_phrases: Mapped[list] = mapped_column(JSON, default=list)
    result_json: Mapped[dict] = mapped_column(JSON, default=dict)   # full report for re-opening
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    user = relationship("User", back_populates="analyses")


class HeadlineComparison(Base):
    __tablename__ = "headline_comparison"
    comparison_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    headline: Mapped[str] = mapped_column(String(500))
    article_text: Mapped[str] = mapped_column(Text)
    similarity_score: Mapped[float] = mapped_column(Float)
    comparison_result: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReferenceSource(Base):
    __tablename__ = "reference_sources"
    source_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_name: Mapped[str] = mapped_column(String(200))
    article_title: Mapped[str] = mapped_column(String(500))
    article_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    publication_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    article_content: Mapped[str] = mapped_column(Text)
    source_category: Mapped[str] = mapped_column(String(60), default="General")
    is_sample: Mapped[int] = mapped_column(Integer, default=0)   # 1 = demo record authored for TruthLens


class ClaimVerification(Base):
    __tablename__ = "claim_verification"
    verification_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    submitted_claim: Mapped[str] = mapped_column(Text)
    matching_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    similarity_score: Mapped[float] = mapped_column(Float)
    verification_status: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
