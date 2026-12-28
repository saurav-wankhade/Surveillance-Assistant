
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Observation(BaseModel):
    timestamp_seconds: float = Field(ge=0)
    timestamp: str
    scene_id: int = Field(ge=1)
    description: str
    entities: list[str]
    evidence_type: Literal["direct_observation", "inference"]


class ObservationResult(BaseModel):
    video_summary: str
    observations: list[Observation]
    limitations: list[str]


class DetectedEvent(BaseModel):
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(ge=0)
    category: str
    description: str
    scene_id: int = Field(ge=1)
    entities: list[str]
    supporting_observations: list[str]
    concern_level: Literal["none", "low", "moderate", "high"]

    @model_validator(mode="after")
    def validate_event_times(self):
        if self.end_seconds < self.start_seconds:
            raise ValueError("Event end time cannot precede start time.")
        return self


class EventResult(BaseModel):
    events: list[DetectedEvent]
    limitations: list[str]


class VideoAnalysis(BaseModel):
    video_summary: str
    observations: list[Observation]
    events: list[DetectedEvent]
    limitations: list[str]
