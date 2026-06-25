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


@router.post("/pipeline/run")
async def trigger_pipeline(request: Request):
    """手动触发热点流水线"""
    db = request.app.state.db
    from app.hotspot.pipeline import HotspotPipeline
    from app.hotspot.providers.mock_provider import MockProvider
    from app.hotspot.filter import HotspotFilter
    from app.hotspot.queue import QueueManager
    from app.hotspot.generator import AutoGenerator
    from app.services.video_service import VideoService

    provider = MockProvider()
    filter_inst = HotspotFilter()
    queue = QueueManager(db)
    video_service = VideoService(db)
    generator = AutoGenerator(db, video_service)
    pipeline = HotspotPipeline(db, provider, filter_inst, queue, generator)

    result = await pipeline.run()
    return {
        "total": result.total,
        "passed_filter": result.passed_filter,
        "high_priority": result.high_priority,
        "normal_priority": result.normal_priority,
        "generated": result.generated,
    }


@router.get("/pipeline/status")
def pipeline_status(request: Request):
    """查看流水线运行状态"""
    db = request.app.state.db
    from app.hotspot.queue import QueueManager
    queue = QueueManager(db)
    queue_items = queue.list(status="pending")
    today_count = queue.daily_count()
    return {
        "queue_pending": len(queue_items),
        "today_generated": today_count,
        "daily_limit": 3,
    }
