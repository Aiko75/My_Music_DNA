from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from ..database_session import DatabaseSession
from .models import Recording, Work
from .queries import list_recordings, list_works, recording_details, required, work_details
from .schemas import CatalogText, Page, RecordingDetail, RecordingPatch, WorkDetail, WorkPatch
from .service import update_metadata

router = APIRouter(prefix="/catalog", tags=["catalog"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=2_147_483_647)]


@router.get("/works")
def works(session: DatabaseSession, limit: Limit = 20, offset: Offset = 0,
          q: Annotated[CatalogText | None, Query(max_length=300)] = None) -> Page[WorkDetail]:
    return list_works(session, limit, offset, q.strip() if q else None)


@router.get("/works/{work_id}")
def work(work_id: UUID, session: DatabaseSession) -> WorkDetail:
    return work_details(session, [required(session, Work, work_id)])[0]


@router.get("/works/{work_id}/recordings")
def recordings(work_id: UUID, session: DatabaseSession, limit: Limit = 20,
               offset: Offset = 0) -> Page[RecordingDetail]:
    return list_recordings(session, work_id, limit, offset)


@router.get("/recordings/{recording_id}")
def recording(recording_id: UUID, session: DatabaseSession) -> RecordingDetail:
    return recording_details(session, [required(session, Recording, recording_id)])[0]


@router.patch("/works/{work_id}", response_model=WorkDetail)
def patch_work(work_id: UUID, payload: WorkPatch, session: DatabaseSession):
    return update_metadata(session, work_id, payload)


@router.patch("/recordings/{recording_id}", response_model=RecordingDetail)
def patch_recording(recording_id: UUID, payload: RecordingPatch, session: DatabaseSession):
    return update_metadata(session, recording_id, payload)
