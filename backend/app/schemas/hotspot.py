from pydantic import BaseModel
from datetime import datetime


class HotspotResponse(BaseModel):
    id: str
    title: str
    priority_score: float
    created_at: datetime
