from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from app.services.compliance_service import ComplianceService

router = APIRouter()


class ComplianceCheckRequest(BaseModel):
    video_id: str


@router.post("/check")
def check_compliance(req: ComplianceCheckRequest, request: Request = None):
    svc = ComplianceService(request.app.state.db)
    try:
        return svc.check_video(req.video_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
