
import os
import time
import re
import argparse
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError
from google.genai import types

from src.event_extractor import (
    ObservationResult,
    EventResult,
    VideoAnalysis,
)
from src.video_metadata import get_video_duration


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL")

MAX_CONTENT_GENERATION_ATTEMPTS = 3


def generate_content_with_retry(client, **request):
    """Retry video-analysis requests when Gemini is temporarily unavailable."""

    for attempt in range(MAX_CONTENT_GENERATION_ATTEMPTS):
        try:
            return client.models.generate_content(**request)
        except ServerError as error:
            if (
                error.code != 503
                or attempt == MAX_CONTENT_GENERATION_ATTEMPTS - 1
            ):
                raise

            delay_seconds = 5 * (2 ** attempt)
            print(
                "Gemini is temporarily unavailable. "
                f"Retrying in {delay_seconds} seconds."
            )
            time.sleep(delay_seconds)


def upload_video(client, video_path):
    """Upload a specified video and wait for Gemini processing."""

    print("\nUploading video...")

    video_file = client.files.upload(file=str(video_path))

    print(f"Upload started: {video_file.name}")

    start_time = time.monotonic()
    timeout = 600

    while True:
        video_file = client.files.get(name=video_file.name)

        state = video_file.state.name if video_file.state else "UNKNOWN"
        print(f"Video processing state: {state}")

        if state == "ACTIVE":
            print("Video is ready for analysis.")
            return video_file

        if state == "FAILED":
            raise RuntimeError(
                "Gemini failed to process the uploaded video."
            )

        if time.monotonic() - start_time > timeout:
            raise TimeoutError("Video processing timed out.")

        time.sleep(5)


def validate_observation_timestamps(result, duration):
    """Validate numeric timestamps and their MM:SS representations."""

    for observation in result.observations:
        timestamp = observation.timestamp

        if not re.fullmatch(r"\d{2,}:\d{2}", timestamp):
            raise ValueError(
                f"Invalid timestamp format: {timestamp}"
            )

        minutes, seconds = map(int, timestamp.split(":"))

        if seconds >= 60:
            raise ValueError(
                f"Invalid MM:SS timestamp: {timestamp}"
            )

        expected_seconds = minutes * 60 + seconds

        if abs(
            observation.timestamp_seconds - expected_seconds
        ) > 0.5:
            raise ValueError(
                f"Timestamp mismatch: "
                f"{observation.timestamp_seconds}s vs {timestamp}"
            )

        if observation.timestamp_seconds > duration + 0.5:
            raise ValueError(
                f"Invalid observation timestamp: "
                f"{observation.timestamp_seconds}s"
            )


def extract_observations(
    client,
    video_file,
    duration,
    raw_observations_path,
):
    """Stage 1: Extract chronological visual observations."""

    prompt = f"""
    Analyse the entire surveillance video carefully.

    Original video duration: {duration:.2f} seconds.

    Your task is to document what is visually observable.
    Do not classify suspicious events or infer criminal intent.

    OBSERVATION REQUIREMENTS:

    1. Examine the entire video chronologically.
    2. Identify meaningful changes in people, vehicles,
       objects and their movements.
    3. Record multiple observations when an activity
       develops over time. Do not summarize an entire
       sequence in a single observation.
    4. Capture the beginning, middle and end of meaningful
       activities whenever visible.
    5. Track changes in movement and behaviour, including:
       - A person approaching, stopping, waiting or leaving.
       - A person looking around or interacting with a boundary,
         gate, door or other structure.
       - A person changing direction or moving along a perimeter.
       - An object being carried, placed, left behind or retrieved.
       - A vehicle approaching, stopping, entering or exiting.
       - Multiple vehicles passing through a gate, including
         whether one follows closely behind another.
    6. Describe these actions only when they are actually
       visible. Do not assume an action occurred.
    7. Identify scene transitions and assign a new scene_id
       whenever the camera or physical location changes.
    8. Do not assume entities in different scenes are identical.
    9. Use consistent entity labels within each scene,
       such as Person 1, Vehicle 1 and Package 1.
    10. Distinguish direct observations from interpretations.
    11. Prefer specific descriptions of visible actions over
        vague summaries such as "a person is walking".
    12. Do not omit relevant changes simply because they
        appear ordinary or last only briefly.

    TIMESTAMP RULES:

    13. All timestamps must use the ORIGINAL VIDEO timeline.
        The video starts at 00:00 and ends at
        {duration:.2f} seconds.

    14. timestamp_seconds MUST be the numeric equivalent
        of timestamp, measured from the beginning of the
        ORIGINAL video.

    15. Convert timestamps using:
        total_seconds = (minutes * 60) + seconds.

    16. Examples:
        00:15 = 15
        00:45 = 45
        01:00 = 60
        01:06 = 66
        01:13 = 73
        01:15 = 75

    17. CRITICAL: Never use the seconds component alone.
        For example:
        01:00 MUST have timestamp_seconds = 60, NOT 1.
        01:06 MUST have timestamp_seconds = 66, NOT 1.
        01:13 MUST have timestamp_seconds = 73, NOT 1.

    18. Scene transitions MUST NOT reset either timestamp.
    19. Both timestamp fields MUST represent exactly
        the same moment in the original video.
    20. Never generate timestamps beyond the original
        video duration of {duration:.2f} seconds.

    Return a detailed chronological list of observations.
    Include visual limitations where relevant, particularly
    when an action cannot be clearly determined from the footage.

    Return JSON matching the required schema.
    """

    print("\nStage 1: Extracting observations...")

    response = generate_content_with_retry(
        client,
        model=MODEL_NAME,
        contents=[video_file, prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ObservationResult,
        ),
    )

    raw_observations_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw_observations_path.write_text(
        response.text,
        encoding="utf-8",
    )

    print(f"Raw observations saved to: {raw_observations_path}")

    result = ObservationResult.model_validate_json(response.text)

    validate_observation_timestamps(result, duration)

    print(f"Extracted {len(result.observations)} observations.")

    return result


def extract_events(
    client,
    observations,
    duration,
    raw_events_path,
):
    """Stage 2: Group observations into meaningful events."""

    prompt = f"""
    You are analysing structured surveillance observations.

    Original video duration: {duration:.2f} seconds.

    Below are observations extracted from the video:

    {observations.model_dump_json(indent=2)}

    Your task is to group related observations into meaningful
    events.

    REQUIREMENTS:

    1. Use only the supplied observations as evidence.
    2. Group observations that describe the same activity.
    3. Do not invent actions or events.
    4. Preserve the original scene_id.
    5. Never combine different scenes into one event.
    6. Use accurate start and end timestamps based on the
       supporting observations.
    7. Reference supporting observations using their exact
       descriptions.
    8. Distinguish ordinary activities from potentially
       concerning behaviour.
    9. Do not assume criminal intent.
    10. Never generate timestamps outside the video duration.

    Return meaningful events and analysis limitations.

    Return JSON matching the required schema.
    """

    print("\nStage 2: Extracting events...")

    response = generate_content_with_retry(
        client,
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=EventResult,
        ),
    )

    raw_events_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw_events_path.write_text(
        response.text,
        encoding="utf-8",
    )

    print(f"Raw events saved to: {raw_events_path}")

    result = EventResult.model_validate_json(response.text)

    for event in result.events:
        if (
            event.start_seconds > duration + 0.5
            or event.end_seconds > duration + 0.5
        ):
            raise ValueError(
                f"Invalid event timestamps: "
                f"{event.start_seconds} - {event.end_seconds}"
            )

    print(f"Extracted {len(result.events)} events.")

    return result


def save_analysis(analysis, output_path):
    """Save the combined, validated analysis."""

    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        analysis.model_dump_json(indent=4),
        encoding="utf-8",
    )

    print(f"\nAnalysis saved to: {output_path}")


def process_video(video_path, output_dir):
    """
    Process any supplied video and save its analysis
    inside the supplied output directory.

    Returns the validated VideoAnalysis object.
    """

    video_path = Path(video_path)
    output_dir = Path(output_dir)

    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing.")

    if not MODEL_NAME:
        raise ValueError("GEMINI_MODEL is missing.")

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    if video_path.suffix.lower() != ".mp4":
        raise ValueError("Only MP4 videos are currently supported.")

    output_path = output_dir / "analysis.json"
    raw_observations_path = output_dir / "raw_observations.json"
    raw_events_path = output_dir / "raw_events.json"

    duration = get_video_duration(video_path)

    print(f"\nProcessing video: {video_path.name}")
    print(f"Video duration: {duration:.2f} seconds")

    client = genai.Client(api_key=API_KEY)

    video_file = upload_video(client, video_path)

    observations = extract_observations(
        client,
        video_file,
        duration,
        raw_observations_path,
    )

    events = extract_events(
        client,
        observations,
        duration,
        raw_events_path,
    )

    analysis = VideoAnalysis(
        video_summary=observations.video_summary,
        observations=observations.observations,
        events=events.events,
        limitations=list(dict.fromkeys(
            observations.limitations + events.limitations
        )),
    )

    save_analysis(analysis, output_path)

    print("\nVideo processing completed successfully.")

    return analysis


def main():
    parser = argparse.ArgumentParser(
        description="Process a surveillance video using Gemini."
    )

    parser.add_argument(
        "--video",
        type=Path,
        default=Path("videos/surveillance_demo.mp4"),
        help="Path to the MP4 video.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for generated analysis files.",
    )

    args = parser.parse_args()

    output_dir = args.output_dir or (
        Path("output")
        if args.video == Path("videos/surveillance_demo.mp4")
        else Path("output") / args.video.stem
    )

    process_video(args.video, output_dir)


if __name__ == "__main__":
    main()
