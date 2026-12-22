from contextlib import contextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from .errors import CatalogError
from .models import Recording, Work
from .queries import recording_details, required, work_details
from .schemas import RecordingPatch, WorkPatch
from .tables import artists, data_state, provenance, provider_contents, recording_credits, sources, work_credits

MANUAL_SOURCE = "Manual catalog input"


@contextmanager
def mutation(session: Session):
    """Serialize M1 writes before checking identity or loading mutable state."""
    with session.begin():
        singleton = session.scalar(select(data_state.c.id).where(data_state.c.id == 1).with_for_update())
        if singleton != 1:
            raise CatalogError("SERVICE_UNAVAILABLE")
        yield


def bump_version(session: Session) -> None:
    session.execute(update(data_state).where(data_state.c.id == 1).values(
        data_version=data_state.c.data_version + 1, updated_at=func.clock_timestamp(),
    ))


def manual_source(session: Session) -> UUID:
    source_id = session.scalar(
        select(sources.c.id).where(sources.c.source_type == "manual", sources.c.source_name == MANUAL_SOURCE)
        .order_by(sources.c.id).limit(1)
    )
    if source_id is None:
        source_id = uuid4()
        session.execute(insert(sources).values(id=source_id, source_type="manual", source_name=MANUAL_SOURCE))
    return source_id


def write_evidence(session: Session, entity, changes: dict, now: datetime) -> None:
    target = "work_id" if isinstance(entity, Work) else "recording_id"
    source_id = manual_source(session) if any(value is not None for value in changes.values()) else None
    for field, value in changes.items():
        if value is None:
            session.execute(delete(provenance).where(provenance.c[target] == entity.id, provenance.c.field_name == field))
        else:
            statement = pg_insert(provenance).values(
                id=uuid4(), field_name=field, **{target: entity.id},
                metadata_source_id=source_id, verification_status="unverified", recorded_at=now,
            )
            session.execute(statement.on_conflict_do_update(
                index_elements=[provenance.c[target], provenance.c.field_name],
                set_={"metadata_source_id": source_id, "verification_status": "unverified",
                      "recorded_at": now, "evidence_note": None},
            ))


def add_credits(session: Session, entity, credits: list) -> None:
    if not credits:
        return
    pairs = {(credit.artist_id, credit.role) for credit in credits}
    if len(pairs) != len(credits):
        raise CatalogError("INVALID_INPUT")
    artist_ids = {artist_id for artist_id, _ in pairs}
    if set(session.scalars(select(artists.c.id).where(artists.c.id.in_(artist_ids)))) != artist_ids:
        raise CatalogError("INVALID_INPUT")
    table, key = (work_credits, "work_id") if isinstance(entity, Work) else (recording_credits, "recording_id")
    source_id = manual_source(session)
    session.execute(insert(table), [
        {key: entity.id, "artist_id": credit.artist_id, "role": credit.role,
         "metadata_source_id": source_id, "verification_status": "unverified"}
        for credit in credits
    ])


def create_work(session: Session, values: dict, credits: list, confirm_distinct: bool):
    with mutation(session):
        candidate = select(Work.id).where(func.lower(Work.title) == func.lower(values["title"])).limit(1)
        if not confirm_distinct and session.scalar(candidate) is not None:
            raise CatalogError("IDENTITY_CONFIRMATION_REQUIRED")
        now = datetime.now(UTC)
        work = Work(id=uuid4(), **values, review_status="pending", created_at=now, updated_at=now, reviewed_at=now)
        session.add(work)
        session.flush()
        write_evidence(session, work, values, now)
        add_credits(session, work, credits)
        bump_version(session)
        session.refresh(work)
        return work_details(session, [work])[0]


def create_recording(session: Session, work_id: UUID, values: dict, credits: list, confirm_distinct: bool):
    with mutation(session):
        work = required(session, Work, work_id)
        siblings = select(Recording.id).where(Recording.work_id == work.id)
        candidate = siblings.where(
            func.lower(Recording.title).is_not_distinct_from(func.lower(values.get("title"))),
            func.lower(Recording.version_label).is_not_distinct_from(func.lower(values.get("version_label"))),
        ).limit(1)
        if not confirm_distinct and session.scalar(candidate) is not None:
            raise CatalogError("IDENTITY_CONFIRMATION_REQUIRED")
        now = datetime.now(UTC)
        # Only our initial manual review state is attributable to missing recordings.
        if (
            work.review_status == "pending" and work.reviewed_at == work.created_at
            and work.review_after is None and session.scalar(siblings.limit(1)) is None
            and session.scalar(
                select(provenance.c.id)
                .join(sources, provenance.c.metadata_source_id == sources.c.id)
                .where(provenance.c.work_id == work.id, provenance.c.field_name == "title",
                       sources.c.source_type == "manual", sources.c.source_name == MANUAL_SOURCE)
            ) is not None
        ):
            work.review_status = "resolved"
            work.reviewed_at = now
            work.updated_at = now
        recording = Recording(id=uuid4(), work_id=work.id, **values, created_at=now, updated_at=now)
        session.add(recording)
        session.flush()
        write_evidence(session, recording, values, now)
        add_credits(session, recording, credits)
        bump_version(session)
        session.refresh(recording)
        return recording_details(session, [recording])[0]


def update_metadata(session: Session, key: UUID, payload: WorkPatch | RecordingPatch):
    is_work = isinstance(payload, WorkPatch)
    model, detail = (Work, work_details) if is_work else (Recording, recording_details)
    with mutation(session):
        entity = required(session, model, key)
        changes = {
            key: value for key, value in payload.model_dump(exclude_unset=True).items()
            if getattr(entity, key) != value
        }
        if changes:
            now = datetime.now(UTC)
            for field, value in changes.items():
                setattr(entity, field, value)
            entity.updated_at = now
            write_evidence(session, entity, changes, now)
            bump_version(session)
            session.flush()
            session.refresh(entity)
        return detail(session, [entity])[0]


def change_mapping(session: Session, content_id: UUID, recording_id: UUID | None) -> None:
    """Resolve or unlink one mapping. A remap requires explicit unlink first."""
    table = provider_contents
    with mutation(session):
        content = session.execute(select(table).where(table.c.id == content_id)).mappings().one_or_none()
        if content is None:
            raise CatalogError("NOT_FOUND")
        if content["recording_id"] == recording_id and (
            recording_id is not None or content["resolution_status"] == "unresolved"
        ):
            return
        if recording_id is not None:
            if content["recording_id"] is not None or content["content_kind"] not in {"unknown", "single_recording"}:
                raise CatalogError("CONFLICT")
            required(session, Recording, recording_id)
        now = datetime.now(UTC)
        session.execute(update(table).where(table.c.id == content_id).values(
            recording_id=recording_id,
            content_kind="single_recording" if recording_id is not None else content["content_kind"],
            resolution_status="resolved" if recording_id is not None else "unresolved",
            metadata_source_id=manual_source(session) if recording_id is not None else None,
            review_status="resolved" if recording_id is not None else "pending",
            reviewed_at=now, review_after=None, updated_at=now,
        ))
        bump_version(session)
