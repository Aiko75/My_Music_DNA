-- Task 2.6.3a. Review before running on the local My Music DNA cluster.
-- Run as the cluster administrator. This script creates roles only.
-- Set each password separately through psql's \password command.
-- A name collision aborts the transaction and leaves existing roles unchanged.

BEGIN;

CREATE ROLE music_dna_migrator WITH
    LOGIN PASSWORD NULL
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

CREATE ROLE music_dna_runtime WITH
    LOGIN PASSWORD NULL
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

COMMIT;
