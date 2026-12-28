
from uuid import UUID

from fastapi import APIRouter, HTTPException

from src.database import get_connection

router = APIRouter(
    prefix="/api/v1/videos/{video_id}/dashboard",
    tags=["Dashboard"],
)


@router.get("/")
def get_dashboard_overview(video_id: UUID):
    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Video information
            cursor.execute(
                """
                SELECT
                    id,
                    filename,
                    duration_seconds,
                    video_summary,
                    processing_status,
                    created_at
                FROM videos
                WHERE id = %s
                """,
                (video_id,),
            )

            video = cursor.fetchone()

            if video is None:
                raise HTTPException(
                    status_code=404,
                    detail="Video not found",
                )

            # Observation and scene counts
            cursor.execute(
                """
                SELECT
                    (SELECT COUNT(*)
                     FROM observations
                     WHERE video_id = %s),
                    (SELECT COUNT(*)
                     FROM scenes
                     WHERE video_id = %s)
                """,
                (video_id, video_id),
            )

            observation_count, scene_count = cursor.fetchone()

            # Event count
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM events
                WHERE video_id = %s
                """,
                (video_id,),
            )

            event_count = cursor.fetchone()[0]

            # Concern-level distribution
            cursor.execute(
                """
                SELECT concern_level, COUNT(*)
                FROM events
                WHERE video_id = %s
                GROUP BY concern_level
                """,
                (video_id,),
            )

            concern_distribution = {
                "none": 0,
                "low": 0,
                "moderate": 0,
                "high": 0,
            }

            for level, count in cursor.fetchall():
                concern_distribution[level] = count

            # Event category distribution
            cursor.execute(
                """
                SELECT category, COUNT(*)
                FROM events
                WHERE video_id = %s
                GROUP BY category
                ORDER BY COUNT(*) DESC
                """,
                (video_id,),
            )

            category_distribution = [
                {"category": category, "count": count}
                for category, count in cursor.fetchall()
            ]

    return {
        "video": {
            "id": str(video[0]),
            "filename": video[1],
            "duration_seconds": float(video[2]),
            "video_summary": video[3],
            "processing_status": video[4],
            "created_at": video[5].isoformat(),
        },
        "statistics": {
            "total_scenes": scene_count,
            "total_observations": observation_count,
            "total_events": event_count,
            "concern_distribution": concern_distribution,
            "category_distribution": category_distribution,
        },
    }
