
import json
from pathlib import Path
from uuid import UUID, uuid4

from src.database import get_connection
from src.intelligence import build_simulated_telemetry, derive_alert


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
    imported_observations = []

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
                imported_observations.append((observation, observation_id))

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

            # 4. Index each analyzed observation as a searchable keyframe.
            ordered_observations = sorted(
                enumerate(imported_observations),
                key=lambda item: (
                    item[1][0]["timestamp_seconds"],
                    item[0],
                ),
            )

            for frame_number, (_, (observation, observation_id)) in enumerate(
                ordered_observations,
                start=1,
            ):
                cursor.execute(
                    """
                    INSERT INTO video_frames (
                        id,
                        video_id,
                        scene_id,
                        observation_id,
                        frame_number,
                        timestamp_seconds,
                        timestamp_display,
                        description,
                        entities
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        uuid4(),
                        video_id,
                        scene_ids[observation["scene_id"]],
                        observation_id,
                        frame_number,
                        observation["timestamp_seconds"],
                        observation["timestamp"],
                        observation["description"],
                        json.dumps(observation["entities"]),
                    ),
                )

            # Telemetry is synthetic and explicitly uses property-local coordinates.
            for sample in build_simulated_telemetry(
                [item[0] for item in imported_observations]
            ):
                cursor.execute(
                    """
                    INSERT INTO drone_telemetry (
                        id,
                        video_id,
                        frame_number,
                        timestamp_seconds,
                        location,
                        x_m,
                        y_m,
                        altitude_m,
                        heading_deg
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        uuid4(),
                        video_id,
                        sample["frame_number"],
                        sample["timestamp_seconds"],
                        sample["location"],
                        sample["x_m"],
                        sample["y_m"],
                        sample["altitude_m"],
                        sample["heading_deg"],
                    ),
                )

            # 5. Insert events.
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

                alert = derive_alert(event)
                if alert is not None:
                    cursor.execute(
                        """
                        INSERT INTO security_alerts (
                            id,
                            video_id,
                            event_id,
                            alert_type,
                            severity,
                            message,
                            timestamp_seconds
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            uuid4(),
                            video_id,
                            event_id,
                            alert["alert_type"],
                            alert["severity"],
                            alert["message"],
                            event["start_seconds"],
                        ),
                    )

                # 6. Link events to supporting observations.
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

            # 7. Mark the video as completed.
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
