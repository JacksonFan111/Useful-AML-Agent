-- Target design only; not applied or used by the v0.5 offline runtime.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS adil_object (
 tenant_id uuid NOT NULL, kind text NOT NULL, object_id text NOT NULL,
 payload jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant_id,kind,object_id)
);
CREATE TABLE IF NOT EXISTS adil_evidence (
 tenant_id uuid NOT NULL, domain text NOT NULL, evidence_id uuid NOT NULL,
 source_uri text NOT NULL, raw_sha256 text NOT NULL, text_sha256 text NOT NULL,
 extracted_text text NOT NULL, effective_from date, effective_to date,
 PRIMARY KEY(tenant_id,evidence_id)
);
-- Dimension must match a chosen embedding model; this is illustrative only.
CREATE TABLE IF NOT EXISTS adil_chunk (
 tenant_id uuid NOT NULL, evidence_id uuid NOT NULL, ordinal integer NOT NULL,
 content text NOT NULL, embedding vector(1536),
 PRIMARY KEY(tenant_id,evidence_id,ordinal),
 FOREIGN KEY(tenant_id,evidence_id) REFERENCES adil_evidence(tenant_id,evidence_id)
);
-- Production deployment must enforce RLS with a non-owner runtime role and verified tenant context.
