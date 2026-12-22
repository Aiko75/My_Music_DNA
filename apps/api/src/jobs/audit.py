"""Read-only integrity audit for M1 Job records."""

import json
from dataclasses import asdict, dataclass
from datetime import timedelta
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import Connection, case, func, select, text
from sqlalchemy.exc import SQLAlchemyError

from ..config import load_settings
from ..database import make_engine
from .runner import STALE_AFTER
from .schemas import ImportReport, SYNTHETIC_SOURCE
from .tables import import_jobs, jobs


@dataclass(frozen=True)
class Finding:
    code: str
    job_id: UUID | None = None


def inspect_jobs(connection: Connection, stale_after: timedelta = STALE_AFTER) -> list[Finding]:
    """Inspect one consistent snapshot; emit only stable finding codes and IDs."""
    if stale_after <= timedelta(0):
        raise ValueError("Heartbeat expiry must be positive.")
    findings = []
    now = connection.scalar(select(func.statement_timestamp()))
    count_fields = [name for name in ImportReport.model_fields if name != "error_summary"]
    query = select(
        jobs.c.id, jobs.c.type, jobs.c.status, jobs.c.started_at, jobs.c.heartbeat_at,
        import_jobs.c.job_id, import_jobs.c.source,
        *(import_jobs.c[name] for name in count_fields),
        # Legacy report details may contain unrelated data. Only synthetic reports
        # use the JSON summary contract checked by this audit.
        case(
            (import_jobs.c.source == SYNTHETIC_SOURCE, import_jobs.c.error_summary),
            else_=None,
        ).label("error_summary"),
    ).select_from(jobs.outerjoin(import_jobs, jobs.c.id == import_jobs.c.job_id)).order_by(jobs.c.id)

    running = 0
    with connection.execute(query.execution_options(yield_per=250)) as result:
        for row in result.mappings():
            job_id = row["id"]
            if row["type"] == "import" and row["status"] == "running":
                running += 1
                heartbeat = row["heartbeat_at"]
                if heartbeat is None:
                    findings.append(Finding("MISSING_HEARTBEAT", job_id))
                elif heartbeat > now or row["started_at"] is not None and heartbeat < row["started_at"]:
                    findings.append(Finding("INVALID_HEARTBEAT", job_id))
                elif now - heartbeat > stale_after:
                    findings.append(Finding("STALE_HEARTBEAT", job_id))

            if row["type"] == "import" and row["job_id"] is None:
                findings.append(Finding("MISSING_IMPORT_SUBTYPE", job_id))
            elif row["job_id"] is not None:
                try:
                    ImportReport.model_validate({
                        **{name: row[name] for name in count_fields},
                        "error_summary": row["error_summary"],
                    })
                except ValidationError:
                    findings.append(Finding("INVALID_IMPORT_REPORT", job_id))
    if running > 1:
        findings.append(Finding("MULTIPLE_RUNNING_IMPORTS"))
    return findings


def main() -> int:
    try:
        settings = load_settings()
        engine = make_engine(settings.sqlalchemy_url())
        try:
            with engine.begin() as connection:
                connection.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
                findings = inspect_jobs(connection)
        finally:
            engine.dispose()
    except (RuntimeError, SQLAlchemyError):
        print('{"status":"error","code":"INTEGRITY_AUDIT_UNAVAILABLE"}')
        return 2

    print(json.dumps(
        {"status": "findings" if findings else "ok", "findings": [asdict(item) for item in findings]},
        default=str,
    ))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
