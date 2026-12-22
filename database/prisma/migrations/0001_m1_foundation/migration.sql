BEGIN;
-- CreateSchema
CREATE SCHEMA IF NOT EXISTS "public";

-- CreateEnum
CREATE TYPE "ReviewStatus" AS ENUM ('pending', 'deferred', 'skipped', 'resolved');

-- CreateEnum
CREATE TYPE "ArtistType" AS ENUM ('individual', 'group', 'unknown');

-- CreateEnum
CREATE TYPE "VerificationStatus" AS ENUM ('verified', 'unverified', 'inferred');

-- CreateEnum
CREATE TYPE "ContentKind" AS ENUM ('single_recording', 'collection', 'non_music', 'unknown');

-- CreateEnum
CREATE TYPE "ResolutionStatus" AS ENUM ('resolved', 'unresolved', 'ambiguous');

-- CreateEnum
CREATE TYPE "SourceType" AS ENUM ('manual', 'provider', 'external_website', 'inferred', 'other');

-- CreateEnum
CREATE TYPE "JobType" AS ENUM ('import', 'feature_extraction', 'analysis');

-- CreateEnum
CREATE TYPE "JobStatus" AS ENUM ('pending', 'running', 'completed', 'failed');

-- CreateEnum
CREATE TYPE "JobResultStatus" AS ENUM ('success', 'partial', 'none');

-- CreateTable
CREATE TABLE "works" (
    "id" UUID NOT NULL,
    "title" TEXT NOT NULL,
    "original_release_date" DATE,
    "description" TEXT,
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ(3) NOT NULL,
    "review_status" "ReviewStatus",
    "reviewed_at" TIMESTAMPTZ(3),
    "review_after" TIMESTAMPTZ(3),

    CONSTRAINT "works_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "recordings" (
    "id" UUID NOT NULL,
    "work_id" UUID NOT NULL,
    "title" TEXT,
    "version_label" TEXT,
    "duration_ms" INTEGER,
    "release_date" DATE,
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "recordings_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "artists" (
    "id" UUID NOT NULL,
    "name" TEXT NOT NULL,
    "artist_type" "ArtistType" NOT NULL,
    "description" TEXT,
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "artists_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "work_artists" (
    "work_id" UUID NOT NULL,
    "artist_id" UUID NOT NULL,
    "role" TEXT NOT NULL,
    "metadata_source_id" UUID,
    "verification_status" "VerificationStatus" NOT NULL DEFAULT 'unverified',

    CONSTRAINT "work_artists_pkey" PRIMARY KEY ("work_id","artist_id","role")
);

-- CreateTable
CREATE TABLE "recording_artists" (
    "recording_id" UUID NOT NULL,
    "artist_id" UUID NOT NULL,
    "role" TEXT NOT NULL,
    "metadata_source_id" UUID,
    "verification_status" "VerificationStatus" NOT NULL DEFAULT 'unverified',

    CONSTRAINT "recording_artists_pkey" PRIMARY KEY ("recording_id","artist_id","role")
);

-- CreateTable
CREATE TABLE "provider_contents" (
    "id" UUID NOT NULL,
    "provider" TEXT NOT NULL,
    "external_content_id" TEXT NOT NULL,
    "recording_id" UUID,
    "content_title" TEXT,
    "content_url" TEXT,
    "channel_name" TEXT,
    "channel_url" TEXT,
    "content_kind" "ContentKind" NOT NULL DEFAULT 'unknown',
    "resolution_status" "ResolutionStatus" NOT NULL DEFAULT 'unresolved',
    "metadata_source_id" UUID,
    "review_status" "ReviewStatus",
    "reviewed_at" TIMESTAMPTZ(3),
    "review_after" TIMESTAMPTZ(3),
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "provider_contents_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "metadata_sources" (
    "id" UUID NOT NULL,
    "source_type" "SourceType" NOT NULL,
    "source_name" TEXT,
    "source_url" TEXT,
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "metadata_sources_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "catalog_provenance" (
    "id" UUID NOT NULL,
    "work_id" UUID,
    "recording_id" UUID,
    "artist_id" UUID,
    "field_name" TEXT NOT NULL,
    "metadata_source_id" UUID NOT NULL,
    "verification_status" "VerificationStatus" NOT NULL,
    "recorded_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "evidence_note" TEXT,

    CONSTRAINT "catalog_provenance_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "jobs" (
    "id" UUID NOT NULL,
    "type" "JobType" NOT NULL,
    "status" "JobStatus" NOT NULL DEFAULT 'pending',
    "result_status" "JobResultStatus",
    "retry_of_job_id" UUID,
    "error_code" TEXT,
    "error_message" TEXT,
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "started_at" TIMESTAMPTZ(3),
    "finished_at" TIMESTAMPTZ(3),
    "heartbeat_at" TIMESTAMPTZ(3),

    CONSTRAINT "jobs_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "import_jobs" (
    "job_id" UUID NOT NULL,
    "source" TEXT NOT NULL,
    "file_name" TEXT,
    "file_hash" TEXT,
    "file_size_bytes" BIGINT,
    "storage_provider" TEXT,
    "file_reference" TEXT,
    "total_records" INTEGER,
    "processed_count" INTEGER NOT NULL DEFAULT 0,
    "imported_count" INTEGER NOT NULL DEFAULT 0,
    "duplicate_count" INTEGER NOT NULL DEFAULT 0,
    "skipped_count" INTEGER NOT NULL DEFAULT 0,
    "failed_count" INTEGER NOT NULL DEFAULT 0,
    "resolved_count" INTEGER NOT NULL DEFAULT 0,
    "unresolved_count" INTEGER NOT NULL DEFAULT 0,
    "ambiguous_count" INTEGER NOT NULL DEFAULT 0,
    "error_summary" JSONB,

    CONSTRAINT "import_jobs_pkey" PRIMARY KEY ("job_id")
);

-- CreateTable
CREATE TABLE "data_state" (
    "id" SMALLINT NOT NULL DEFAULT 1,
    "data_version" INTEGER NOT NULL DEFAULT 0,
    "updated_at" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "data_state_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "recordings_work_id_idx" ON "recordings"("work_id");

-- CreateIndex
CREATE INDEX "work_artists_artist_id_idx" ON "work_artists"("artist_id");

-- CreateIndex
CREATE INDEX "recording_artists_artist_id_idx" ON "recording_artists"("artist_id");

-- CreateIndex
CREATE INDEX "provider_contents_recording_id_idx" ON "provider_contents"("recording_id");

-- CreateIndex
CREATE UNIQUE INDEX "provider_contents_provider_external_content_id_key" ON "provider_contents"("provider", "external_content_id");

-- CreateIndex
CREATE INDEX "jobs_status_created_at_idx" ON "jobs"("status", "created_at");

-- AddForeignKey
ALTER TABLE "recordings" ADD CONSTRAINT "recordings_work_id_fkey" FOREIGN KEY ("work_id") REFERENCES "works"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "work_artists" ADD CONSTRAINT "work_artists_work_id_fkey" FOREIGN KEY ("work_id") REFERENCES "works"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "work_artists" ADD CONSTRAINT "work_artists_artist_id_fkey" FOREIGN KEY ("artist_id") REFERENCES "artists"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "work_artists" ADD CONSTRAINT "work_artists_metadata_source_id_fkey" FOREIGN KEY ("metadata_source_id") REFERENCES "metadata_sources"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "recording_artists" ADD CONSTRAINT "recording_artists_recording_id_fkey" FOREIGN KEY ("recording_id") REFERENCES "recordings"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "recording_artists" ADD CONSTRAINT "recording_artists_artist_id_fkey" FOREIGN KEY ("artist_id") REFERENCES "artists"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "recording_artists" ADD CONSTRAINT "recording_artists_metadata_source_id_fkey" FOREIGN KEY ("metadata_source_id") REFERENCES "metadata_sources"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "provider_contents" ADD CONSTRAINT "provider_contents_recording_id_fkey" FOREIGN KEY ("recording_id") REFERENCES "recordings"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "provider_contents" ADD CONSTRAINT "provider_contents_metadata_source_id_fkey" FOREIGN KEY ("metadata_source_id") REFERENCES "metadata_sources"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "catalog_provenance" ADD CONSTRAINT "catalog_provenance_work_id_fkey" FOREIGN KEY ("work_id") REFERENCES "works"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "catalog_provenance" ADD CONSTRAINT "catalog_provenance_recording_id_fkey" FOREIGN KEY ("recording_id") REFERENCES "recordings"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "catalog_provenance" ADD CONSTRAINT "catalog_provenance_artist_id_fkey" FOREIGN KEY ("artist_id") REFERENCES "artists"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "catalog_provenance" ADD CONSTRAINT "catalog_provenance_metadata_source_id_fkey" FOREIGN KEY ("metadata_source_id") REFERENCES "metadata_sources"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "jobs" ADD CONSTRAINT "jobs_retry_of_job_id_fkey" FOREIGN KEY ("retry_of_job_id") REFERENCES "jobs"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "import_jobs" ADD CONSTRAINT "import_jobs_job_id_fkey" FOREIGN KEY ("job_id") REFERENCES "jobs"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- My Music DNA | M1 Task 2.4 | TABLET MODE DRAFT
-- Database Design V2 C2/C4/C5, R-02/R-04/R-05/R-06 and B1–B6/B20–B23/B33.
-- Append to a reviewed, unapplied Prisma migration AFTER the 11 tables exist.
-- Do NOT execute on a database with real data. Not yet validated on PostgreSQL.
-- Keep this SQL in migration history; do not run it as an ad hoc schema patch.

-- 1. Required text and duration.
ALTER TABLE "works"
  ADD CONSTRAINT "works_title_nonblank" CHECK ("title" ~ '[^[:space:]]');
ALTER TABLE "artists"
  ADD CONSTRAINT "artists_name_nonblank" CHECK ("name" ~ '[^[:space:]]');
ALTER TABLE "recordings"
  ADD CONSTRAINT "recordings_duration_positive"
  CHECK ("duration_ms" IS NULL OR "duration_ms" > 0);

-- 2. Artist role remains Text in M1; backend owns the controlled role list.
-- Verified/inferred credits must have a non-null source. Quality/evidence is
-- checked by the backend; source existence alone does not establish validity.
ALTER TABLE "work_artists"
  ADD CONSTRAINT "work_artists_role_nonblank" CHECK ("role" ~ '[^[:space:]]'),
  ADD CONSTRAINT "work_artists_verification_source"
    CHECK ("verification_status" = 'unverified' OR "metadata_source_id" IS NOT NULL);
ALTER TABLE "recording_artists"
  ADD CONSTRAINT "recording_artists_role_nonblank" CHECK ("role" ~ '[^[:space:]]'),
  ADD CONSTRAINT "recording_artists_verification_source"
    CHECK ("verification_status" = 'unverified' OR "metadata_source_id" IS NOT NULL);

-- 3. Provider identity and mapping. Unresolved/ambiguous are not resolved.
ALTER TABLE "provider_contents"
  ADD CONSTRAINT "provider_contents_provider_nonblank"
    CHECK ("provider" ~ '[^[:space:]]'),
  ADD CONSTRAINT "provider_contents_external_id_nonblank"
    CHECK ("external_content_id" ~ '[^[:space:]]'),
  ADD CONSTRAINT "provider_contents_mapping_consistency"
    CHECK (
      (("resolution_status" = 'resolved') = ("recording_id" IS NOT NULL))
      AND ("recording_id" IS NULL OR "content_kind" = 'single_recording')
    );
-- Deleting a Recording: explicitly set recording_id=NULL and status=unresolved
-- (and address review fields) in the same transaction before deletion.
-- Do not rely solely on FK ON DELETE SET NULL.

-- 4. Current-only provenance (R-04/DB-50 remains provisional).
-- Standard PostgreSQL UNIQUE semantics allow NULLs to be distinct.
-- With exactly one target, each non-null (target, field) pair is unique.
-- Do not set NULLS NOT DISTINCT on these constraints.
ALTER TABLE "catalog_provenance"
  ADD CONSTRAINT "catalog_provenance_target_xor"
    CHECK (num_nonnulls("work_id", "recording_id", "artist_id") = 1),
  ADD CONSTRAINT "catalog_provenance_field_nonblank"
    CHECK ("field_name" ~ '[^[:space:]]'),
  ADD CONSTRAINT "catalog_provenance_work_field_unique" UNIQUE ("work_id", "field_name"),
  ADD CONSTRAINT "catalog_provenance_recording_field_unique" UNIQUE ("recording_id", "field_name"),
  ADD CONSTRAINT "catalog_provenance_artist_field_unique" UNIQUE ("artist_id", "field_name");
-- Backend: field allowlist per target, evidence quality, current value + provenance
-- update/delete in the same transaction; no audit-history claim.

-- 5. Job lifecycle and M1 scope.
-- Only Import has an implemented subtype at M1; replace the type gate and
-- subtype-check implementation via migration when M3 subtypes are introduced.
ALTER TABLE "jobs"
  ADD CONSTRAINT "jobs_m1_type" CHECK ("type" = 'import'),
  ADD CONSTRAINT "jobs_retry_not_self"
    CHECK ("retry_of_job_id" IS NULL OR "retry_of_job_id" <> "id"),
  ADD CONSTRAINT "jobs_error_code_nonblank"
    CHECK ("error_code" IS NULL OR "error_code" ~ '[^[:space:]]'),
  ADD CONSTRAINT "jobs_result_status_consistency" CHECK (
    CASE "status"
      WHEN 'pending' THEN "result_status" IS NULL
      WHEN 'running' THEN "result_status" IS NULL
      WHEN 'completed' THEN "result_status" IS NOT NULL
        AND "result_status" IN ('success', 'partial')
      WHEN 'failed' THEN "result_status" IS NOT NULL
        AND "result_status" IN ('none', 'partial')
      ELSE FALSE
    END
  ),
  ADD CONSTRAINT "jobs_lifecycle_timestamps" CHECK (
    CASE "status"
      WHEN 'pending' THEN "started_at" IS NULL AND "finished_at" IS NULL
      WHEN 'running' THEN "started_at" IS NOT NULL AND "finished_at" IS NULL
      WHEN 'completed' THEN "started_at" IS NOT NULL AND "finished_at" IS NOT NULL
      -- A job may fail before actual execution starts.
      WHEN 'failed' THEN "finished_at" IS NOT NULL
      ELSE FALSE
    END
    AND ("started_at" IS NULL OR "finished_at" IS NULL OR "finished_at" >= "started_at")
  );

-- 6. Retry = new Job linked to a pre-existing parent of the same type.
-- Proposed M1 implementation: identity/type/retry parent immutable after insert.
-- The parent must already exist when a new retry is inserted, so new edges
-- cannot introduce cycles under normal DML. FK protects parent existence.
CREATE FUNCTION music_dna_guard_job_identity() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'UPDATE' THEN
    IF NEW.id IS DISTINCT FROM OLD.id
       OR NEW.type IS DISTINCT FROM OLD.type
       OR NEW.retry_of_job_id IS DISTINCT FROM OLD.retry_of_job_id THEN
      RAISE EXCEPTION 'Job identity/type/retry parent is immutable'
        USING ERRCODE = '23514';
    END IF;
  END IF;
  IF TG_OP = 'INSERT' AND NEW.retry_of_job_id IS NOT NULL THEN
    IF NEW.retry_of_job_id = NEW.id OR NOT EXISTS (
      SELECT 1 FROM "jobs" p
      WHERE p.id = NEW.retry_of_job_id AND p.type = NEW.type
    ) THEN
      RAISE EXCEPTION 'Retry must reference an existing Job of the same type'
        USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END;
$$;
CREATE TRIGGER "jobs_identity_guard"
BEFORE INSERT OR UPDATE ON "jobs"
FOR EACH ROW EXECUTE FUNCTION music_dna_guard_job_identity();

CREATE FUNCTION music_dna_guard_import_job_identity() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.job_id IS DISTINCT FROM OLD.job_id THEN
    RAISE EXCEPTION 'Import Job identity is immutable' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END;
$$;
CREATE TRIGGER "import_jobs_identity_guard"
BEFORE UPDATE ON "import_jobs"
FOR EACH ROW EXECUTE FUNCTION music_dna_guard_import_job_identity();

-- 7. Exactly-one subtype AT COMMIT.
-- Parent INSERT is allowed before child INSERT within one transaction.
-- Job type CHECK + child PK/FK enforce allowed type and at most one subtype;
-- the deferred triggers enforce existence, including attempted child deletion.
CREATE FUNCTION music_dna_check_import_subtype() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
  target_id uuid;
BEGIN
  IF TG_TABLE_NAME = 'jobs' THEN
    IF TG_OP = 'DELETE' THEN target_id := OLD.id;
    ELSE target_id := NEW.id;
    END IF;
  ELSE
    IF TG_OP = 'DELETE' THEN target_id := OLD.job_id;
    ELSE target_id := NEW.job_id;
    END IF;
  END IF;

  IF EXISTS (SELECT 1 FROM "jobs" j WHERE j.id = target_id)
     AND NOT EXISTS (SELECT 1 FROM "import_jobs" i WHERE i.job_id = target_id) THEN
    RAISE EXCEPTION 'Every M1 Job must have exactly one ImportJob at commit'
      USING ERRCODE = '23514';
  END IF;
  RETURN NULL;
END;
$$;
CREATE CONSTRAINT TRIGGER "jobs_import_subtype_guard"
AFTER INSERT OR DELETE ON "jobs"
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION music_dna_check_import_subtype();
CREATE CONSTRAINT TRIGGER "import_jobs_subtype_guard"
AFTER INSERT OR DELETE ON "import_jobs"
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION music_dna_check_import_subtype();

-- 8. Import report counts (R-05).
-- Cast sums to bigint to avoid overflow during validation itself.
ALTER TABLE "import_jobs"
  ADD CONSTRAINT "import_jobs_source_nonblank"
    CHECK ("source" ~ '[^[:space:]]'),
  ADD CONSTRAINT "import_jobs_storage_provider_nonblank"
    CHECK ("storage_provider" IS NULL OR "storage_provider" ~ '[^[:space:]]'),
  ADD CONSTRAINT "import_jobs_size_nonnegative"
    CHECK ("file_size_bytes" IS NULL OR "file_size_bytes" >= 0),
  ADD CONSTRAINT "import_jobs_counts_nonnegative" CHECK (
    ("total_records" IS NULL OR "total_records" >= 0)
    AND "processed_count" >= 0 AND "imported_count" >= 0
    AND "duplicate_count" >= 0 AND "skipped_count" >= 0 AND "failed_count" >= 0
    AND "resolved_count" >= 0 AND "unresolved_count" >= 0 AND "ambiguous_count" >= 0
  ),
  ADD CONSTRAINT "import_jobs_processed_counts_consistency" CHECK (
    "processed_count"::bigint =
      "imported_count"::bigint + "duplicate_count"::bigint
      + "skipped_count"::bigint + "failed_count"::bigint
  ),
  ADD CONSTRAINT "import_jobs_processed_within_total" CHECK (
    "total_records" IS NULL OR "processed_count" <= "total_records"
  ),
  ADD CONSTRAINT "import_jobs_resolution_counts_consistency" CHECK (
    "imported_count"::bigint =
      "resolved_count"::bigint + "unresolved_count"::bigint + "ambiguous_count"::bigint
  );
-- Counts are a report, NOT a resume checkpoint. M2 commits events + counts
-- + relevant data_version changes atomically; completed report is not rewritten
-- when Catalog changes. Validate error_summary JSON shape and privacy in backend.

-- 9. DataState singleton. Initial seed inside the migration, not optional.
ALTER TABLE "data_state"
  ADD CONSTRAINT "data_state_fixed_key" CHECK ("id" = 1),
  ADD CONSTRAINT "data_state_version_nonnegative" CHECK ("data_version" >= 0);
INSERT INTO "data_state" ("id", "data_version", "updated_at")
VALUES (1, 0, CURRENT_TIMESTAMP);

CREATE FUNCTION music_dna_block_integrity_removal() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'Operation not permitted on integrity-critical table %', TG_TABLE_NAME
    USING ERRCODE = '23514';
END;
$$;
CREATE TRIGGER "data_state_no_delete"
BEFORE DELETE ON "data_state"
FOR EACH ROW EXECUTE FUNCTION music_dna_block_integrity_removal();
CREATE TRIGGER "data_state_no_truncate"
BEFORE TRUNCATE ON "data_state"
FOR EACH STATEMENT EXECUTE FUNCTION music_dna_block_integrity_removal();
CREATE TRIGGER "import_jobs_no_truncate"
BEFORE TRUNCATE ON "import_jobs"
FOR EACH STATEMENT EXECUTE FUNCTION music_dna_block_integrity_removal();

-- Backend transaction pattern (illustrative SQL, not executed here):
-- UPDATE "data_state"
-- SET "data_version" = "data_version" + 1, "updated_at" = CURRENT_TIMESTAMP
-- WHERE "id" = 1;
-- Must assert one row updated, and commit alongside relevant mutation.
-- No automatic increment for Job polling/status changes.

-- OPEN GATES BEFORE ACCEPTANCE:
-- * Validate Prisma migration generation and constraint retention (nullable UQ).
-- * Test every constraint, NULL branches, rollback, trigger concurrency and
--   retry chain behavior using PostgreSQL on an isolated DB.
-- * App validates roles, provenance field/evidence compatibility, controlled
--   codes, dates/URLs, JSON shape, review policy and safe logging.
-- * Job state transitions, claims, locking, one-heavy-job concurrency,
--   heartbeat/recovery, terminal report immutability: design/test in M1 Task 5.
-- * Preserve source data and handle deletion/review/version transactionally.
-- * Restore to an isolated fresh DB using a controlled process; verify singleton,
--   valid subtype/retry graph and constraints after restore; stop/fence old jobs.
-- * Restrict app database role from disabling triggers, schema DDL or TRUNCATE.
-- * UUID and updated_at managed by Prisma: raw inserts/updates must set as needed.

COMMIT;
