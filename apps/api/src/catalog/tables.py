from sqlalchemy import Column, DateTime, Integer, SmallInteger, Table, Text
from sqlalchemy.dialects.postgresql import ENUM, UUID

from .models import Base


def table(name, *columns):
    return Table(name, Base.metadata, *columns, schema="public")


def enum(name, *values):
    return ENUM(*values, name=name, schema="public", create_type=False)


verification = enum("VerificationStatus", "verified", "unverified", "inferred")
review = enum("ReviewStatus", "pending", "deferred", "skipped", "resolved")
artists = table("artists", Column("id", UUID, primary_key=True))


def credit_table(name, key):
    return table(
        name, Column(key, UUID, primary_key=True), Column("artist_id", UUID, primary_key=True),
        Column("role", Text, primary_key=True), Column("metadata_source_id", UUID),
        Column("verification_status", verification, nullable=False),
    )


work_credits = credit_table("work_artists", "work_id")
recording_credits = credit_table("recording_artists", "recording_id")
sources = table(
    "metadata_sources", Column("id", UUID, primary_key=True),
    Column("source_type", enum("SourceType", "manual", "provider", "external_website", "inferred", "other")),
    Column("source_name", Text),
)
provenance = table(
    "catalog_provenance", Column("id", UUID, primary_key=True),
    Column("work_id", UUID), Column("recording_id", UUID),
    Column("field_name", Text), Column("metadata_source_id", UUID),
    Column("verification_status", verification), Column("recorded_at", DateTime(timezone=True)),
    Column("evidence_note", Text),
)
data_state = table(
    "data_state", Column("id", SmallInteger, primary_key=True),
    Column("data_version", Integer), Column("updated_at", DateTime(timezone=True)),
)
provider_contents = table(
    "provider_contents", Column("id", UUID, primary_key=True), Column("recording_id", UUID),
    Column("content_kind", enum("ContentKind", "single_recording", "collection", "non_music", "unknown")),
    Column("resolution_status", enum("ResolutionStatus", "resolved", "unresolved", "ambiguous")),
    Column("metadata_source_id", UUID), Column("review_status", review),
    Column("reviewed_at", DateTime(timezone=True)), Column("review_after", DateTime(timezone=True)),
    Column("updated_at", DateTime(timezone=True)),
)
