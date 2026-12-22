-- My Music DNA | M1 Task 2.5 | synthetic fixture draft
-- Run ONLY after reviewed schema + custom migration in a fresh isolated
-- PostgreSQL database named music_dna_m1_test. Never run against personal data.
-- Example later: psql -X -v ON_ERROR_STOP=1 -d music_dna_m1_test -f m1-fixtures.sql
-- One-time fixture. Recreate test DB through migrations before repeating.
-- Stable test IDs are intentionally explicit; all people, titles, URLs/IDs,
-- source descriptions and Job reports below are fictional/synthetic.
BEGIN;

DO $$
BEGIN
  IF current_database() <> 'music_dna_m1_test' THEN
    RAISE EXCEPTION 'Refusing fixtures outside music_dna_m1_test';
  END IF;
  IF EXISTS (SELECT 1 FROM works) OR EXISTS (SELECT 1 FROM recordings)
     OR EXISTS (SELECT 1 FROM artists) OR EXISTS (SELECT 1 FROM work_artists)
     OR EXISTS (SELECT 1 FROM recording_artists) OR EXISTS (SELECT 1 FROM provider_contents)
     OR EXISTS (SELECT 1 FROM metadata_sources) OR EXISTS (SELECT 1 FROM catalog_provenance)
     OR EXISTS (SELECT 1 FROM jobs) OR EXISTS (SELECT 1 FROM import_jobs)
     OR (SELECT count(*) FROM data_state) <> 1
     OR NOT EXISTS (SELECT 1 FROM data_state WHERE id=1 AND data_version=0) THEN
    RAISE EXCEPTION 'Expected a fresh migrated test DB with initial data_state';
  END IF;
END;
$$;

INSERT INTO metadata_sources (id, source_type, source_name) VALUES
  ('60000000-0000-4000-8000-000000000001','manual','Synthetic catalog evidence');

-- W01 and W02 share a title but are intentionally distinct Works.
-- W03 has no Recording.
INSERT INTO works (id,title,description,updated_at) VALUES
  ('10000000-0000-4000-8000-000000000001','Mây Giấy [fixture]','Synthetic work A',CURRENT_TIMESTAMP),
  ('10000000-0000-4000-8000-000000000002','Mây Giấy [fixture]','Synthetic distinct work B',CURRENT_TIMESTAMP),
  ('10000000-0000-4000-8000-000000000003','Đèn Sao [fixture]',NULL,CURRENT_TIMESTAMP);

INSERT INTO recordings (id,work_id,title,version_label,duration_ms,updated_at) VALUES
  ('20000000-0000-4000-8000-000000000001','10000000-0000-4000-8000-000000000001','Mây Giấy [fixture]','original',180000,CURRENT_TIMESTAMP),
  ('20000000-0000-4000-8000-000000000002','10000000-0000-4000-8000-000000000001','Mây Giấy Acoustic [fixture]','acoustic',195000,CURRENT_TIMESTAMP),
  ('20000000-0000-4000-8000-000000000003','10000000-0000-4000-8000-000000000002',NULL,NULL,NULL,CURRENT_TIMESTAMP);

-- Same-name artists, distinct identity.
INSERT INTO artists (id,name,artist_type,updated_at) VALUES
  ('30000000-0000-4000-8000-000000000001','Nghệ sĩ A [fixture]','individual',CURRENT_TIMESTAMP),
  ('30000000-0000-4000-8000-000000000002','Nghệ sĩ A [fixture]','individual',CURRENT_TIMESTAMP);

INSERT INTO work_artists (work_id,artist_id,role,metadata_source_id,verification_status) VALUES
  ('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001','composer','60000000-0000-4000-8000-000000000001','verified'),
  ('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001','lyricist','60000000-0000-4000-8000-000000000001','verified'),
  ('10000000-0000-4000-8000-000000000002','30000000-0000-4000-8000-000000000002','composer',NULL,'unverified');

INSERT INTO recording_artists (recording_id,artist_id,role,metadata_source_id,verification_status) VALUES
  ('20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001','main_artist','60000000-0000-4000-8000-000000000001','verified'),
  ('20000000-0000-4000-8000-000000000002','30000000-0000-4000-8000-000000000001','main_artist',NULL,'unverified');

-- C01 and C02 are two provider contents for the same R01. C03 is R02.
-- C04 is a collection, not an individual recording. C05 is unresolved.
INSERT INTO provider_contents
 (id,provider,external_content_id,recording_id,content_title,content_kind,resolution_status,metadata_source_id,updated_at)
VALUES
 ('40000000-0000-4000-8000-000000000001','youtube','fixture-only-mv','20000000-0000-4000-8000-000000000001','Mây Giấy MV [fixture]','single_recording','resolved','60000000-0000-4000-8000-000000000001',CURRENT_TIMESTAMP),
 ('40000000-0000-4000-8000-000000000002','youtube','fixture-only-lyric','20000000-0000-4000-8000-000000000001','Mây Giấy Lyric [fixture]','single_recording','resolved','60000000-0000-4000-8000-000000000001',CURRENT_TIMESTAMP),
 ('40000000-0000-4000-8000-000000000003','youtube','fixture-only-acoustic','20000000-0000-4000-8000-000000000002','Mây Giấy Acoustic [fixture]','single_recording','resolved','60000000-0000-4000-8000-000000000001',CURRENT_TIMESTAMP),
 ('40000000-0000-4000-8000-000000000004','youtube','fixture-only-collection',NULL,'Synthetic compilation','collection','unresolved',NULL,CURRENT_TIMESTAMP),
 ('40000000-0000-4000-8000-000000000005','youtube','fixture-only-unknown',NULL,NULL,'unknown','unresolved',NULL,CURRENT_TIMESTAMP);

INSERT INTO catalog_provenance
 (id,work_id,recording_id,artist_id,field_name,metadata_source_id,verification_status,evidence_note)
VALUES
 ('50000000-0000-4000-8000-000000000001','10000000-0000-4000-8000-000000000001',NULL,NULL,'title','60000000-0000-4000-8000-000000000001','verified','Synthetic source confirms fixture title'),
 ('50000000-0000-4000-8000-000000000002','10000000-0000-4000-8000-000000000002',NULL,NULL,'title','60000000-0000-4000-8000-000000000001','verified','Synthetic source confirms distinct fixture work'),
 ('50000000-0000-4000-8000-000000000003',NULL,'20000000-0000-4000-8000-000000000001',NULL,'duration_ms','60000000-0000-4000-8000-000000000001','verified','Synthetic duration evidence'),
 ('50000000-0000-4000-8000-000000000004',NULL,NULL,'30000000-0000-4000-8000-000000000001','name','60000000-0000-4000-8000-000000000001','verified','Synthetic artist name evidence');

-- J01 failed before execution. J02 is a new, pending retry of J01.
-- There are no Listening History events or production import processing in M1.
-- Both reports are empty: all counters = 0.
INSERT INTO jobs (id,type,status,result_status,finished_at,error_code,error_message) VALUES
 ('70000000-0000-4000-8000-000000000001','import','failed','none',CURRENT_TIMESTAMP,'FIXTURE_FAILURE','Synthetic failure before start');
INSERT INTO import_jobs (job_id,source) VALUES
 ('70000000-0000-4000-8000-000000000001','google_takeout');

INSERT INTO jobs (id,type,status,retry_of_job_id) VALUES
 ('70000000-0000-4000-8000-000000000002','import','pending','70000000-0000-4000-8000-000000000001');
INSERT INTO import_jobs (job_id,source) VALUES
 ('70000000-0000-4000-8000-000000000002','google_takeout');

-- Initial Catalog fixture is one batch of relevant data changes.
-- Do not increment for creating the Job records themselves.
UPDATE data_state SET data_version=data_version+1,updated_at=CURRENT_TIMESTAMP WHERE id=1;
COMMIT;

-- Expected row counts (in shown order): 3,3,2,3,2,5,1,4,2,2,1.
-- data_state(id=1).data_version = 1.
SELECT 'works' AS entity,count(*) FROM works
UNION ALL SELECT 'recordings',count(*) FROM recordings
UNION ALL SELECT 'artists',count(*) FROM artists
UNION ALL SELECT 'work_artists',count(*) FROM work_artists
UNION ALL SELECT 'recording_artists',count(*) FROM recording_artists
UNION ALL SELECT 'provider_contents',count(*) FROM provider_contents
UNION ALL SELECT 'metadata_sources',count(*) FROM metadata_sources
UNION ALL SELECT 'catalog_provenance',count(*) FROM catalog_provenance
UNION ALL SELECT 'jobs',count(*) FROM jobs
UNION ALL SELECT 'import_jobs',count(*) FROM import_jobs
UNION ALL SELECT 'data_state',count(*) FROM data_state;
SELECT id,data_version FROM data_state;
