-- Apply as the migration owner after the M1 schema exists.
BEGIN;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
  works, recordings, artists, work_artists, recording_artists,
  provider_contents, metadata_sources, catalog_provenance
TO music_dna_runtime;
GRANT SELECT, INSERT, UPDATE ON TABLE jobs, import_jobs TO music_dna_runtime;
GRANT SELECT, UPDATE (data_version, updated_at) ON TABLE data_state TO music_dna_runtime;
COMMIT;
