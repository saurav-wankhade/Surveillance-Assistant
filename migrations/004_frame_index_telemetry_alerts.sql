CREATE TABLE video_frames (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    scene_id UUID NOT NULL,
    observation_id UUID NOT NULL,
    frame_number INTEGER NOT NULL CHECK (frame_number >= 1),
    timestamp_seconds NUMERIC(10, 2) NOT NULL CHECK (timestamp_seconds >= 0),
    timestamp_display VARCHAR(20) NOT NULL,
    description TEXT NOT NULL,
    entities JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (scene_id, video_id)
        REFERENCES scenes(id, video_id) ON DELETE CASCADE,
    FOREIGN KEY (observation_id, video_id)
        REFERENCES observations(id, video_id) ON DELETE CASCADE,
    UNIQUE (video_id, frame_number),
    UNIQUE (observation_id)
);

CREATE INDEX idx_video_frames_timestamp
    ON video_frames(video_id, timestamp_seconds);

CREATE INDEX idx_video_frames_entities
    ON video_frames USING GIN(entities);

WITH ordered_observations AS (
    SELECT
        o.id AS observation_id,
        o.video_id,
        o.scene_id,
        o.timestamp_seconds,
        o.timestamp_display,
        o.description,
        o.entities,
        ROW_NUMBER() OVER (
            PARTITION BY o.video_id
            ORDER BY o.timestamp_seconds, o.id
        )::INTEGER AS frame_number
    FROM observations o
)
INSERT INTO video_frames (
    video_id,
    scene_id,
    observation_id,
    frame_number,
    timestamp_seconds,
    timestamp_display,
    description,
    entities
)
SELECT
    video_id,
    scene_id,
    observation_id,
    frame_number,
    timestamp_seconds,
    timestamp_display,
    description,
    entities
FROM ordered_observations;

CREATE TABLE drone_telemetry (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    frame_number INTEGER NOT NULL CHECK (frame_number >= 1),
    timestamp_seconds NUMERIC(10, 2) NOT NULL CHECK (timestamp_seconds >= 0),
    location VARCHAR(100) NOT NULL,
    x_m NUMERIC(8, 2) NOT NULL,
    y_m NUMERIC(8, 2) NOT NULL,
    altitude_m NUMERIC(7, 2) NOT NULL CHECK (altitude_m >= 0),
    heading_deg NUMERIC(6, 2) NOT NULL
        CHECK (heading_deg >= 0 AND heading_deg < 360),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (video_id, frame_number)
        REFERENCES video_frames(video_id, frame_number) ON DELETE CASCADE,
    UNIQUE (video_id, frame_number)
);

CREATE INDEX idx_drone_telemetry_timestamp
    ON drone_telemetry(video_id, timestamp_seconds);

INSERT INTO drone_telemetry (
    video_id,
    frame_number,
    timestamp_seconds,
    location,
    x_m,
    y_m,
    altitude_m,
    heading_deg
)
SELECT
    f.video_id,
    f.frame_number,
    f.timestamp_seconds,
    CASE
        WHEN f.description ILIKE '%gate%'
          OR f.description ILIKE '%entrance%' THEN 'main gate'
        WHEN f.description ILIKE '%warehouse%'
          OR f.description ILIKE '%yard%' THEN 'warehouse perimeter'
        WHEN f.description ILIKE '%road%'
          OR f.description ILIKE '%street%'
          OR f.description ILIKE '%sidewalk%' THEN 'perimeter road'
        ELSE 'property patrol'
    END,
    CASE
        WHEN f.description ILIKE '%gate%'
          OR f.description ILIKE '%entrance%' THEN 0
        WHEN f.description ILIKE '%warehouse%'
          OR f.description ILIKE '%yard%' THEN 18
        WHEN f.description ILIKE '%road%'
          OR f.description ILIKE '%street%'
          OR f.description ILIKE '%sidewalk%' THEN 24
        ELSE 10
    END,
    CASE
        WHEN f.description ILIKE '%gate%'
          OR f.description ILIKE '%entrance%' THEN 0
        WHEN f.description ILIKE '%warehouse%'
          OR f.description ILIKE '%yard%' THEN 8
        WHEN f.description ILIKE '%road%'
          OR f.description ILIKE '%street%'
          OR f.description ILIKE '%sidewalk%' THEN -6
        ELSE 14
    END,
    18 + ((f.frame_number - 1) % 3),
    ((f.frame_number - 1) * 45) % 360
FROM video_frames f;

CREATE TABLE security_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    event_id UUID NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL
        CHECK (severity IN ('info', 'warning', 'critical')),
    message TEXT NOT NULL,
    timestamp_seconds NUMERIC(10, 2) NOT NULL
        CHECK (timestamp_seconds >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (event_id, video_id)
        REFERENCES events(id, video_id) ON DELETE CASCADE,
    UNIQUE (event_id, alert_type)
);

CREATE INDEX idx_security_alerts_video_time
    ON security_alerts(video_id, timestamp_seconds);

INSERT INTO security_alerts (
    video_id,
    event_id,
    alert_type,
    severity,
    message,
    timestamp_seconds
)
SELECT
    e.video_id,
    e.id,
    CASE
        WHEN e.concern_level IN ('moderate', 'high')
            THEN 'elevated_concern'
        WHEN lower(e.category || ' ' || e.description) LIKE '%loiter%'
            THEN 'loitering'
        WHEN lower(e.category || ' ' || e.description) LIKE '%tailgat%'
          OR lower(e.category || ' ' || e.description)
                LIKE '%follows closely behind%'
            THEN 'vehicle_tailgating'
        WHEN (
            lower(e.category || ' ' || e.description) LIKE '%package%'
            OR lower(e.category || ' ' || e.description) LIKE '%box%'
        ) AND (
            lower(e.description) LIKE '%unattended%'
            OR lower(e.description) LIKE '%walks away%'
            OR lower(e.description) LIKE '%left behind%'
        )
            THEN 'unattended_object'
        ELSE 'perimeter_interaction'
    END,
    CASE
        WHEN e.concern_level = 'high' THEN 'critical'
        WHEN e.concern_level = 'moderate'
          OR lower(e.category || ' ' || e.description) LIKE '%loiter%'
          OR lower(e.category || ' ' || e.description) LIKE '%tailgat%'
          OR lower(e.category || ' ' || e.description)
                LIKE '%follows closely behind%'
          OR (
              (
                  lower(e.category || ' ' || e.description) LIKE '%package%'
                  OR lower(e.category || ' ' || e.description) LIKE '%box%'
              ) AND (
                  lower(e.description) LIKE '%unattended%'
                  OR lower(e.description) LIKE '%walks away%'
                  OR lower(e.description) LIKE '%left behind%'
              )
          )
            THEN 'warning'
        ELSE 'info'
    END,
    e.description,
    e.start_seconds
FROM events e
WHERE e.concern_level IN ('moderate', 'high')
   OR lower(e.category || ' ' || e.description) LIKE '%loiter%'
   OR lower(e.category || ' ' || e.description) LIKE '%tailgat%'
   OR lower(e.category || ' ' || e.description)
        LIKE '%follows closely behind%'
   OR (
       (
           lower(e.category || ' ' || e.description) LIKE '%package%'
           OR lower(e.category || ' ' || e.description) LIKE '%box%'
       ) AND (
           lower(e.description) LIKE '%unattended%'
           OR lower(e.description) LIKE '%walks away%'
           OR lower(e.description) LIKE '%left behind%'
       )
   )
   OR (
       lower(e.category || ' ' || e.description) LIKE '%gate%'
       AND (
           lower(e.category || ' ' || e.description) LIKE '%interact%'
           OR lower(e.category || ' ' || e.description) LIKE '%boundary%'
       )
   );
