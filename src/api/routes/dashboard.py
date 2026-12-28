
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from src.auth import get_current_admin
from src.database import get_connection

router = APIRouter(
    prefix="/api/v1/videos/{video_id}/dashboard",
    tags=["Dashboard"],
)


@router.get("/")
def get_video_dashboard(
    video_id: UUID,
    admin: dict = Depends(get_current_admin),
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, filename, duration_seconds, video_summary, processing_status, created_at "
                "FROM videos WHERE id = %s",
                (video_id,),
            )
            video = cursor.fetchone()

            if video is None:
                raise HTTPException(status_code=404, detail="Video not found.")

            cursor.execute(
                "SELECT COUNT(*) FROM scenes WHERE video_id = %s",
                (video_id,),
            )
            scene_count = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM observations WHERE video_id = %s",
                (video_id,),
            )
            observation_count = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM events WHERE video_id = %s",
                (video_id,),
            )
            event_count = cursor.fetchone()[0]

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
                row[0]: row[1] for row in cursor.fetchall()
            }

            cursor.execute(
                """
                SELECT category, COUNT(*)
                FROM events
                WHERE video_id = %s
                GROUP BY category
                """,
                (video_id,),
            )
            category_distribution = {
                row[0]: row[1] for row in cursor.fetchall()
            }

    return {
        "video": {
            "id": str(video[0]),
            "filename": video[1],
            "duration_seconds": float(video[2]),
            "video_summary": video[3],
            "processing_status": video[4],
            "created_at": video[5],
        },
        "statistics": {
            "total_scenes": scene_count,
            "total_observations": observation_count,
            "total_events": event_count,
            "concern_distribution": {
                "none": concern_distribution.get("none", 0),
                "low": concern_distribution.get("low", 0),
                "moderate": concern_distribution.get("moderate", 0),
                "high": concern_distribution.get("high", 0),
            },
            "category_distribution": [
                {"category": category, "count": count}
                for category, count in category_distribution.items()
            ],
        },
    }
