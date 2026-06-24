from fastapi import APIRouter, Depends, HTTPException, Request
from app.schemas.video import VideoCreateRequest, VideoResponse
from app.schemas.common import PaginatedResponse
from app.services.video_service import VideoService

router = APIRouter()


def _get_svc(request: Request) -> VideoService:
    return VideoService(request.app.state.db)


@router.post("/generate", response_model=VideoResponse)
async def generate_video(req: VideoCreateRequest, request: Request):
    svc = _get_svc(request)
    return await svc.create(req.script, req.title or "")


@router.get("", response_model=PaginatedResponse)
def list_videos(skip: int = 0, limit: int = 20, request: Request = None):
    svc = _get_svc(request)
    items = svc.list(skip=skip, limit=limit)
    return {"total": len(items), "items": items}


@router.get("/{video_id}", response_model=VideoResponse)
def get_video(video_id: str, request: Request = None):
    svc = _get_svc(request)
    video = svc.get(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return video


@router.delete("/{video_id}")
def delete_video(video_id: str, request: Request = None):
    svc = _get_svc(request)
    if not svc.delete(video_id):
        raise HTTPException(status_code=404, detail="Video not found")
    return {"ok": True}


@router.post("/{video_id}/regenerate", response_model=VideoResponse)
async def regenerate_video(video_id: str, request: Request = None):
    svc = _get_svc(request)
    video = svc.get(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return await svc.create(video["script"], video["title"])
