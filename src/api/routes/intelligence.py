from uuid import UUID

from fastapi import APIRouter, Depends, Query

from src.auth import get_current_admin
from src.database import get_connection

router = APIRouter(
    prefix="/api/v1/videos/{video_id}",
    tags=["Video Intelligence"],
)


@router.get("/frames")
def list_video_frames(
    video_id: UUID,
    keyword: str | None = Query(default=None, min_length=1, max_length=200),
    start_seconds: float | None = Query(default=None, ge=0),
    end_seconds: float | None = Query(default=None, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: dict = Depends(get_current_admin),
):
    conditions = ["f.video_id = %s"]
    parameters: list[object] = [video_id]

    if keyword:
        conditions.append(
            "(f.description ILIKE %s OR f.entities::text ILIKE %s)"
        )
        search_term = f"%{keyword}%"
        parameters.extend([search_term, search_term])

    if start_seconds is not None:
        conditions.append("f.timestamp_seconds >= %s")
        parameters.append(start_seconds)

    if end_seconds is not None:
        conditions.append("f.timestamp_seconds <= %s")
        parameters.append(end_seconds)

    query = f"""
        SELECT
            f.id,
            f.frame_number,
            f.timestamp_seconds,
            f.timestamp_display,
            s.scene_number,
            f.description,
            f.entities
        FROM video_frames f
        JOIN scenes s ON s.id = f.scene_id
        WHERE {" AND ".join(conditions)}
        ORDER BY f.timestamp_seconds, f.frame_number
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
            "frame_number": row[1],
            "timestamp_seconds": float(row[2]),
            "timestamp": row[3],
            "scene_number": row[4],
            "description": row[5],
            "entities": row[6],
        }
        for row in rows
    ]


@router.get("/telemetry")
def list_drone_telemetry(
    video_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: dict = Depends(get_current_admin),
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    frame_number,
                    timestamp_seconds,
                    location,
                    x_m,
                    y_m,
                    altitude_m,
                    heading_deg
                FROM drone_telemetry
                WHERE video_id = %s
                ORDER BY timestamp_seconds, frame_number
                LIMIT %s OFFSET %s
                """,
                (video_id, limit, offset),
            )
            rows = cursor.fetchall()

    return [
        {
            "frame_number": row[0],
            "timestamp_seconds": float(row[1]),
            "location": row[2],
            "x_m": float(row[3]),
            "y_m": float(row[4]),
            "altitude_m": float(row[5]),
            "heading_deg": float(row[6]),
        }
        for row in rows
    ]


@router.get("/alerts")
def list_security_alerts(
    video_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: dict = Depends(get_current_admin),
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    event_id,
                    alert_type,
                    severity,
                    message,
                    timestamp_seconds
                FROM security_alerts
                WHERE video_id = %s
                ORDER BY timestamp_seconds, id
                LIMIT %s OFFSET %s
                """,
                (video_id, limit, offset),
            )
            rows = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "event_id": str(row[1]),
            "alert_type": row[2],
            "severity": row[3],
            "message": row[4],
            "timestamp_seconds": float(row[5]),
        }
        for row in rows
    ]
