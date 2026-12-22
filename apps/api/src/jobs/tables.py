from sqlalchemy import Column, DateTime, Integer, MetaData, Table, Text
from sqlalchemy.dialects.postgresql import ENUM, JSONB, UUID

metadata = MetaData(schema="public")

jobs = Table(
    "jobs", metadata,
    Column("id", UUID, primary_key=True),
    Column("type", ENUM("import", "feature_extraction", "analysis", name="JobType", schema="public", create_type=False)),
    Column("status", ENUM("pending", "running", "completed", "failed", name="JobStatus", schema="public", create_type=False)),
    Column("result_status", ENUM("success", "partial", "none", name="JobResultStatus", schema="public", create_type=False)),
    Column("retry_of_job_id", UUID),
    Column("error_code", Text),
    Column("error_message", Text),
    Column("created_at", DateTime(timezone=True)),
    Column("started_at", DateTime(timezone=True)),
    Column("finished_at", DateTime(timezone=True)),
    Column("heartbeat_at", DateTime(timezone=True)),
)

import_jobs = Table(
    "import_jobs", metadata,
    Column("job_id", UUID, primary_key=True),
    Column("source", Text),
    Column("total_records", Integer),
    Column("processed_count", Integer),
    Column("imported_count", Integer),
    Column("duplicate_count", Integer),
    Column("skipped_count", Integer),
    Column("failed_count", Integer),
    Column("resolved_count", Integer),
    Column("unresolved_count", Integer),
    Column("ambiguous_count", Integer),
    Column("error_summary", JSONB(none_as_null=True)),
)
