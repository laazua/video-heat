from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional


class VideoCreateRequest(BaseModel):
    script: str
    title: Optional[str] = None

    @field_validator("script")
    @classmethod
    def script_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("script cannot be empty")
        return v.strip()


class VideoResponse(BaseModel):
    id: str
    title: str
    script: str
    status: str  # pending / generating / completed / failed
    video_path: Optional[str] = None
    duration: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
