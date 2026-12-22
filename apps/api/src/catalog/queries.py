from collections import defaultdict
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .errors import CatalogError
from .models import Recording, Work
from .schemas import CreditDetail, Page, RecordingDetail, WorkDetail
from .tables import recording_credits, work_credits


def required(session: Session, model, key: UUID):
    entity = session.get(model, key)
    if entity is None:
        raise CatalogError("NOT_FOUND")
    return entity


def credits_by_id(session, table, key, ids):
    grouped = defaultdict(list)
    if ids:
        result = session.execute(
            select(key, table.c.artist_id, table.c.role, table.c.verification_status)
            .where(key.in_(ids))
            .order_by(table.c.artist_id, table.c.role)
        )
        for entity_id, artist_id, role, status in result:
            grouped[entity_id].append(
                CreditDetail(artist_id=artist_id, role=role, verification_status=status)
            )
    return grouped


def work_details(session: Session, works: list[Work]) -> list[WorkDetail]:
    ids = [work.id for work in works]
    credits = credits_by_id(session, work_credits, work_credits.c.work_id, ids)
    counts = dict(session.execute(
        select(Recording.work_id, func.count()).where(Recording.work_id.in_(ids))
        .group_by(Recording.work_id)
    ).tuples().all()) if ids else {}
    return [
        WorkDetail(
            id=w.id, title=w.title, original_release_date=w.original_release_date,
            description=w.description, recording_count=counts.get(w.id, 0), credits=credits[w.id],
            review_status=w.review_status, reviewed_at=w.reviewed_at, review_after=w.review_after,
            created_at=w.created_at, updated_at=w.updated_at,
        )
        for w in works
    ]


def recording_details(session: Session, recordings: list[Recording]) -> list[RecordingDetail]:
    ids = [recording.id for recording in recordings]
    credits = credits_by_id(session, recording_credits, recording_credits.c.recording_id, ids)
    return [
        RecordingDetail(
            id=r.id, work_id=r.work_id, title=r.title, version_label=r.version_label,
            duration_ms=r.duration_ms, release_date=r.release_date, credits=credits[r.id],
            created_at=r.created_at, updated_at=r.updated_at,
        )
        for r in recordings
    ]


def list_works(session: Session, limit: int, offset: int, q: str | None) -> Page[WorkDetail]:
    query = select(Work).order_by(Work.created_at, Work.id)
    if q:
        query = query.where(Work.title.icontains(q, autoescape=True))
    items = list(session.scalars(query.offset(offset).limit(limit + 1)))
    return Page(items=work_details(session, items[:limit]), limit=limit, offset=offset, has_more=len(items) > limit)


def list_recordings(session: Session, work_id: UUID, limit: int, offset: int) -> Page[RecordingDetail]:
    required(session, Work, work_id)
    query = select(Recording).where(Recording.work_id == work_id).order_by(Recording.created_at, Recording.id)
    items = list(session.scalars(query.offset(offset).limit(limit + 1)))
    return Page(items=recording_details(session, items[:limit]), limit=limit, offset=offset, has_more=len(items) > limit)
