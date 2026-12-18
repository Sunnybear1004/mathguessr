"""API 요청/응답 스키마 (Pydantic)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SequenceInput(BaseModel):
    kind: Literal["terms", "formula", "recurrence", "range"] = "terms"
    text: str = Field("", max_length=2000)
    start: int = Field(1, ge=-1000, le=10**6)
    count: int = Field(15, ge=3, le=200)
    initial: str = Field("", max_length=500)
    range_start: int = 1
    range_end: int = 100


class PatternOptions(BaseModel):
    differences: bool = True
    interpolation: bool = True
    recurrence: bool = True
    number_theory: bool = True


class PatternRequest(BaseModel):
    input: SequenceInput
    options: PatternOptions = PatternOptions()


class GenerateRequest(BaseModel):
    input: SequenceInput | None = None
    topic: str | None = Field(None, max_length=500)
    guidance: str = Field("", max_length=500)


class CheckValidateRequest(BaseModel):
    expression: str = Field(..., max_length=400)
    input: SequenceInput | None = None


class VerifyRequest(BaseModel):
    statement: str = Field(..., max_length=400)
    input: SequenceInput | None = None
    start: int = 1
    end: int = 200
    max_counterexamples: int = Field(10, ge=1, le=50)


class ExplainRequest(BaseModel):
    conjecture: dict[str, Any]
    verification: dict[str, Any] | None = None
    input: SequenceInput | None = None


class ResearchBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    input_data: dict[str, Any] = {}
    analysis: dict[str, Any] | None = None
    conjectures: list[dict[str, Any]] = []
    selected_conjecture_id: str | None = None
    verification: dict[str, Any] | None = None
    explanation: dict[str, Any] | None = None
    notes: str = ""
    status: str = "UNVERIFIED"


class ResearchCreate(ResearchBase):
    pass


class ResearchUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    input_data: dict[str, Any] | None = None
    analysis: dict[str, Any] | None = None
    conjectures: list[dict[str, Any]] | None = None
    selected_conjecture_id: str | None = None
    verification: dict[str, Any] | None = None
    explanation: dict[str, Any] | None = None
    notes: str | None = None
    status: str | None = None


class ResearchOut(ResearchBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class ResearchSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    status: str
    input_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime
