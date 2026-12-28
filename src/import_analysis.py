
import json
from pathlib import Path
from uuid import UUID, uuid4

from src.database import get_connection


def import_analysis(
    video_id: str,
    analysis_path: Path,
    duration: float,
):
    """
    Import processed analysis into an existing video record.

    The video record must already exist in the database
    with processing_status='processing'.
    """

    video_id = UUID(str(video_id))
    analysis_path = Path(analysis_path)

    if not analysis_path.exists():
        raise FileNotFoundError(
            f"Analysis file not found: {analysis_path}"
        )

    with analysis_path.open("r", encoding="utf-8") as file:
        analysis = json.load(file)

    scene_ids = {}
    observation_ids = {}

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # 1. Verify that the video record exists.
            cursor.execute(
                """
                SELECT id
                FROM videos
                WHERE id = %s
                """,
                (video_id,),
            )

            if cursor.fetchone() is None:
                raise ValueError(
                    f"Video record not found: {video_id}"
                )

            # 2. Insert scenes.
            scene_numbers = sorted({
                observation["scene_id"]
                for observation in analysis["observations"]
            })

            for scene_number in scene_numbers:
                scene_id = uuid4()
                scene_ids[scene_number] = scene_id

                cursor.execute(
                    """
                    INSERT INTO scenes (
                        id,
                        video_id,
                        scene_number
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (scene_id, video_id, scene_number),
                )

            # 3. Insert observations.
            for observation in analysis["observations"]:
                observation_id = uuid4()

                observation_ids[
                    observation["description"]
                ] = observation_id

                cursor.execute(
                    """
                    INSERT INTO observations (
                        id,
                        video_id,
                        scene_id,
                        timestamp_seconds,
                        timestamp_display,
                        description,
                        entities,
                        evidence_type
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        observation_id,
                        video_id,
                        scene_ids[observation["scene_id"]],
                        observation["timestamp_seconds"],
                        observation["timestamp"],
                        observation["description"],
                        json.dumps(observation["entities"]),
                        observation["evidence_type"],
                    ),
                )

            # 4. Insert events.
            for event in analysis["events"]:
                event_id = uuid4()

                cursor.execute(
                    """
                    INSERT INTO events (
                        id,
                        video_id,
                        scene_id,
                        start_seconds,
                        end_seconds,
                        category,
                        description,
                        entities,
                        concern_level
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        event_id,
                        video_id,
                        scene_ids[event["scene_id"]],
                        event["start_seconds"],
                        event["end_seconds"],
                        event["category"],
                        event["description"],
                        json.dumps(event["entities"]),
                        event["concern_level"],
                    ),
                )

                # 5. Link events to supporting observations.
                for description in event["supporting_observations"]:
                    observation_id = observation_ids.get(description)

                    if observation_id is None:
                        raise ValueError(
                            f"Supporting observation not found: "
                            f"{description}"
                        )

                    cursor.execute(
                        """
                        INSERT INTO event_observations (
                            event_id,
                            observation_id,
                            video_id
                        )
                        VALUES (%s, %s, %s)
                        """,
                        (event_id, observation_id, video_id),
                    )

            # 6. Mark the video as completed.
            cursor.execute(
                """
                UPDATE videos
                SET
                    duration_seconds = %s,
                    video_summary = %s,
                    processing_status = 'completed'
                WHERE id = %s
                """,
                (
                    duration,
                    analysis["video_summary"],
                    video_id,
                ),
            )

    print("Import completed successfully!")
    print(f"Video ID: {video_id}")
    print(f"Scenes imported: {len(scene_ids)}")
    print(
        f"Observations imported: "
        f"{len(analysis['observations'])}"
    )
    print(f"Events imported: {len(analysis['events'])}")

    return {
        "video_id": str(video_id),
        "scenes": len(scene_ids),
        "observations": len(analysis["observations"]),
        "events": len(analysis["events"]),
    }
