
-- ==========================================
-- Surveillance Intelligence
-- Initial Database Schema
-- PostgreSQL 18
-- ==========================================

-- 1. Videos
CREATE TABLE videos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    duration_seconds NUMERIC(10, 2) NOT NULL
        CHECK (duration_seconds > 0),
    video_summary TEXT,
    processing_status VARCHAR(30) NOT NULL DEFAULT 'completed'
        CHECK (
            processing_status IN (
                'pending',
                'processing',
                'completed',
                'failed'
            )
        ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Scenes
CREATE TABLE scenes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    scene_number INTEGER NOT NULL CHECK (scene_number >= 1),

    UNIQUE (video_id, scene_number),
    UNIQUE (id, video_id)
);

-- 3. Observations
CREATE TABLE observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    scene_id UUID NOT NULL,
    timestamp_seconds NUMERIC(10, 2) NOT NULL
        CHECK (timestamp_seconds >= 0),
    timestamp_display VARCHAR(20) NOT NULL,
    description TEXT NOT NULL,
    entities JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence_type VARCHAR(30) NOT NULL
        CHECK (
            evidence_type IN (
                'direct_observation',
                'inference'
            )
        ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (scene_id, video_id)
        REFERENCES scenes(id, video_id) ON DELETE CASCADE,

    UNIQUE (id, video_id)
);

-- 4. Events
CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    scene_id UUID NOT NULL,
    start_seconds NUMERIC(10, 2) NOT NULL
        CHECK (start_seconds >= 0),
    end_seconds NUMERIC(10, 2) NOT NULL
        CHECK (end_seconds >= start_seconds),
    category VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    entities JSONB NOT NULL DEFAULT '[]'::jsonb,
    concern_level VARCHAR(20) NOT NULL
        CHECK (
            concern_level IN (
                'none',
                'low',
                'moderate',
                'high'
            )
        ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (scene_id, video_id)
        REFERENCES scenes(id, video_id) ON DELETE CASCADE,

    UNIQUE (id, video_id)
);

-- 5. Event-to-observation relationships
CREATE TABLE event_observations (
    event_id UUID NOT NULL,
    observation_id UUID NOT NULL,
    video_id UUID NOT NULL,

    PRIMARY KEY (event_id, observation_id),

    FOREIGN KEY (event_id, video_id)
        REFERENCES events(id, video_id) ON DELETE CASCADE,

    FOREIGN KEY (observation_id, video_id)
        REFERENCES observations(id, video_id) ON DELETE CASCADE
);

-- ==========================================
-- Indexes
-- ==========================================

CREATE INDEX idx_scenes_video_id
    ON scenes(video_id);

CREATE INDEX idx_observations_video_id
    ON observations(video_id);

CREATE INDEX idx_observations_scene_id
    ON observations(scene_id);

CREATE INDEX idx_observations_timestamp
    ON observations(video_id, timestamp_seconds);

CREATE INDEX idx_events_video_id
    ON events(video_id);

CREATE INDEX idx_events_scene_id
    ON events(scene_id);

CREATE INDEX idx_events_start_seconds
    ON events(video_id, start_seconds);

CREATE INDEX idx_events_concern_level
    ON events(concern_level);

CREATE INDEX idx_event_observations_observation
    ON event_observations(observation_id);
