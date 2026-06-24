from fastapi import APIRouter, HTTPException, Request
from app.schemas.hotspot import HotspotResponse
from app.schemas.common import PaginatedResponse
from app.schemas.video import VideoResponse
from app.services.hotspot_service import HotspotService

router = APIRouter()


def _get_svc(request: Request) -> HotspotService:
    return HotspotService(request.app.state.db)


@router.get("", response_model=PaginatedResponse)
def list_hotspots(skip: int = 0, limit: int = 20, request: Request = None):
    svc = _get_svc(request)
    items = svc.list(skip=skip, limit=limit)
    return {"total": len(items), "items": items}


@router.post("/{hotspot_id}/generate", response_model=VideoResponse)
def generate_from_hotspot(hotspot_id: str, request: Request = None):
    svc = _get_svc(request)
    try:
        return svc.create_video(hotspot_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
