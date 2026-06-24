from fastapi import Header, HTTPException
from app.config import settings


async def verify_token(x_api_token: str = Header(...)) -> bool:
    """验证 API Token"""
    if x_api_token != settings.api_token:
        raise HTTPException(status_code=401, detail="Invalid token")
    return True
