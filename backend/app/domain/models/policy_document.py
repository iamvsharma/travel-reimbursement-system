from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, JSON
from datetime import date
from sqlalchemy import Date
from app.domain.models.base import Base

class PolicyDocumentModel(Base):
    __tablename__ = "policy_documents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    policy_id: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    section: Mapped[str] = mapped_column(String(100), nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(String, nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(JSON, nullable=True)  # JSON float array for vector compatibility

