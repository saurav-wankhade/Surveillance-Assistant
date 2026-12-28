# Drone Security Analyst

## Feature spec

The analyst turns surveillance footage into a searchable activity record so a
property owner can review what happened, when it happened, and which events
need attention.

Key requirements:

1. Analyze uploaded video into timestamped observations and grouped events,
   retaining evidence and scene context for follow-up questions.
2. Search analyzed frames by visible object/activity or timestamp and correlate
   those records with simulated drone location, altitude, and heading.
3. Apply explicit alert rules to detected events and present the resulting
   alerts alongside the supporting event description.

## Architecture

```text
MP4 upload
  -> Gemini video analysis
     -> observations and events
        -> PostgreSQL scenes, observations, events, and evidence links
        -> searchable keyframe index
        -> simulated telemetry samples
        -> deterministic alert rules
  -> FastAPI authenticated query endpoints
  -> React dashboard, event log, and evidence-grounded assistant
```

## Prototype assumptions and limits

- The frame index contains one searchable **keyframe record per analyzed
  observation**, not every encoded video frame or an image thumbnail.
- Telemetry is synthetic, property-local example data aligned to analyzed
  timestamps. Its coordinates and altitude are not GPS readings or a live
  drone feed.
- Alert rules escalate model events labeled moderate/high, and identify
  loitering, vehicle tailgating, packages or boxes explicitly described as
  unattended/left behind, and gate or boundary interactions from event text.
  These rules are triage signals, not proof of wrongdoing.
- Gemini's visual analysis and the stored observations remain the source of
  evidence. The assistant is instructed not to assert facts absent from those
  records.

## Setup and verification

Apply migrations `001` through `004` to the configured PostgreSQL database,
then configure the environment values used by the API and video processor
(including `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and
`GEMINI_QA_MODEL`). Run the API and frontend using the existing project setup.
Newly uploaded and processed videos populate their keyframe, simulated
telemetry, and alert records during analysis import.

Run the focused rule and telemetry tests with:

```sh
python -m unittest discover -s tests
```

Build the frontend with:

```sh
cd frontend && npm run build
```

For production, replace simulated telemetry with the drone's timestamped
telemetry stream and store actual sampled frame images/thumbnails alongside
the searchable metadata.
