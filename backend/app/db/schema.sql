-- Ghost Tracks persistence schema (Postgres + PostGIS).
-- Applied automatically by docker-compose on first boot. The MVP runs against an
-- in-process store; this schema is the production target (decision D5).

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Normalized drawing inputs (the deterministic generation input).
CREATE TABLE IF NOT EXISTS drawings (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    kind          TEXT NOT NULL CHECK (kind IN ('strokes', 'svg')),
    raw           JSONB NOT NULL,           -- original strokes or svg path
    canonical     JSONB NOT NULL,           -- resampled unit-bbox polyline
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Async generation jobs.
CREATE TABLE IF NOT EXISTS generation_jobs (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    drawing_id    UUID REFERENCES drawings(id) ON DELETE CASCADE,
    mode          TEXT NOT NULL CHECK (mode IN ('anywhere', 'near_me')),
    status        TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'running', 'succeeded', 'failed')),
    constraints   JSONB NOT NULL DEFAULT '{}'::jsonb,
    reason        TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Ranked route candidates with geo-indexed snapped routes.
CREATE TABLE IF NOT EXISTS candidates (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id        UUID NOT NULL REFERENCES generation_jobs(id) ON DELETE CASCADE,
    rank          INTEGER NOT NULL,
    distance_m    DOUBLE PRECISION NOT NULL,
    shape_error_m DOUBLE PRECISION NOT NULL,
    low_fidelity  BOOLEAN NOT NULL DEFAULT FALSE,
    placement     JSONB NOT NULL,           -- center/scale/rotation
    route         GEOMETRY(LineString, 4326) NOT NULL,
    target_outline GEOMETRY(LineString, 4326),
    metadata      JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_candidates_job ON candidates (job_id, rank);
CREATE INDEX IF NOT EXISTS idx_candidates_route_gix ON candidates USING GIST (route);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON generation_jobs (status);
