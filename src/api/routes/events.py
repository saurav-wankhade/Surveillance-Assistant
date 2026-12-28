
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_admin
from src.database import get_connection

router = APIRouter(
    prefix="/api/v1/videos/{video_id}/events",
    tags=["Events"],
)


@router.get("/")
def list_events(
    video_id: UUID,
    concern_level: str | None = Query(
        default=None,
        pattern="^(none|low|moderate|high)$",
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: dict = Depends(get_current_admin),
):
    conditions = ["e.video_id = %s"]
    parameters = [video_id]

    if concern_level is not None:
        conditions.append("e.concern_level = %s")
        parameters.append(concern_level)

    query = f"""
        SELECT
            e.id,
            e.start_seconds,
            e.end_seconds,
            s.scene_number,
            e.category,
            e.description,
            e.entities,
            e.concern_level
        FROM events e
        JOIN scenes s ON s.id = e.scene_id
        WHERE {" AND ".join(conditions)}
        ORDER BY e.start_seconds ASC
        LIMIT %s OFFSET %s
    """

    parameters.extend([limit, offset])

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, parameters)
            rows = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "start_seconds": float(row[1]),
            "end_seconds": float(row[2]),
            "scene_number": row[3],
            "category": row[4],
            "description": row[5],
            "entities": row[6],
            "concern_level": row[7],
        }
        for row in rows
    ]


@router.get("/{event_id}")
def get_event(
    video_id: UUID,
    event_id: UUID,
    admin: dict = Depends(get_current_admin),
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    e.id,
                    e.start_seconds,
                    e.end_seconds,
                    s.scene_number,
                    e.category,
                    e.description,
                    e.entities,
                    e.concern_level
                FROM events e
                JOIN scenes s ON s.id = e.scene_id
                WHERE e.id = %s AND e.video_id = %s
                """,
                (event_id, video_id),
            )

            event = cursor.fetchone()

            if event is None:
                raise HTTPException(
                    status_code=404,
                    detail="Event not found",
                )

            cursor.execute(
                """
                SELECT
                    o.id,
                    o.timestamp_seconds,
                    o.timestamp_display,
                    o.description,
                    o.evidence_type
                FROM event_observations eo
                JOIN observations o ON o.id = eo.observation_id
                WHERE eo.event_id = %s
                ORDER BY o.timestamp_seconds ASC
                """,
                (event_id,),
            )

            supporting_observations = cursor.fetchall()

    return {
        "id": str(event[0]),
        "start_seconds": float(event[1]),
        "end_seconds": float(event[2]),
        "scene_number": event[3],
        "category": event[4],
        "description": event[5],
        "entities": event[6],
        "concern_level": event[7],
        "supporting_observations": [
            {
                "id": str(row[0]),
                "timestamp_seconds": float(row[1]),
                "timestamp": row[2],
                "description": row[3],
                "evidence_type": row[4],
            }
            for row in supporting_observations
        ],
    }
