from uuid import UUID

from fastapi import APIRouter

from ..catalog.schemas import RecordingCreate, RecordingDetail, WorkCreate, WorkDetail
from ..catalog.service import create_recording, create_work
from ..database_session import DatabaseSession

router = APIRouter(prefix="/import/manual", tags=["manual import"])
OPTIONS = {"credits", "confirm_distinct"}


@router.post("/works", status_code=201, response_model=WorkDetail)
def new_work(payload: WorkCreate, session: DatabaseSession):
    return create_work(session, payload.model_dump(exclude=OPTIONS), payload.credits, payload.confirm_distinct)


@router.post("/works/{work_id}/recordings", status_code=201, response_model=RecordingDetail)
def new_recording(work_id: UUID, payload: RecordingCreate, session: DatabaseSession):
    return create_recording(
        session, work_id, payload.model_dump(exclude=OPTIONS), payload.credits, payload.confirm_distinct,
    )
