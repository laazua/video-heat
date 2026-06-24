from pathlib import Path

from fastapi import Depends, FastAPI

from app.api import auth
from app.api.videos import router as videos_router
from app.api.hotspots import router as hotspots_router
from app.api.compliance import router as compliance_router
from app.config import settings
from app.db.json_db import JSONDatabase

app = FastAPI(title="Video-Heat API", version="0.1.0")

# 初始化数据库（eager）
app.state.db = JSONDatabase(settings.db_path)

# 确保必要目录存在
Path(settings.video_output_dir).mkdir(parents=True, exist_ok=True)
Path(settings.cache_dir).mkdir(parents=True, exist_ok=True)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/auth/verify")
def verify_auth(_=Depends(auth.verify_token)):
    """验证 API Token 有效性"""
    return {"ok": True}


# 注册受保护的路由
app.include_router(
    videos_router,
    prefix="/api/videos",
    tags=["视频"],
    dependencies=[Depends(auth.verify_token)],
)
app.include_router(
    hotspots_router,
    prefix="/api/hotspots",
    tags=["热点"],
    dependencies=[Depends(auth.verify_token)],
)
app.include_router(
    compliance_router,
    prefix="/api/compliance",
    tags=["合规"],
    dependencies=[Depends(auth.verify_token)],
)
