
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_admin
from src.database import get_connection

router = APIRouter(
    prefix="/api/v1/videos/{video_id}/observations",
    tags=["Observations"],
)


@router.get("/")
def list_observations(
    video_id: UUID,
    scene_number: int | None = Query(default=None, ge=1),
    evidence_type: str | None = Query(
        default=None,
        pattern="^(direct_observation|inference)$",
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: dict = Depends(get_current_admin),
):
    conditions = ["o.video_id = %s"]
    parameters = [video_id]

    if scene_number is not None:
        conditions.append("s.scene_number = %s")
        parameters.append(scene_number)

    if evidence_type is not None:
        conditions.append("o.evidence_type = %s")
        parameters.append(evidence_type)

    query = f"""
        SELECT
            o.id,
            o.timestamp_seconds,
            o.timestamp_display,
            s.scene_number,
            o.description,
            o.entities,
            o.evidence_type
        FROM observations o
        JOIN scenes s ON s.id = o.scene_id
        WHERE {" AND ".join(conditions)}
        ORDER BY o.timestamp_seconds ASC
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
            "timestamp_seconds": float(row[1]),
            "timestamp": row[2],
            "scene_number": row[3],
            "description": row[4],
            "entities": row[5],
            "evidence_type": row[6],
        }
        for row in rows
    ]


@router.get("/{observation_id}")
def get_observation(
    video_id: UUID,
    observation_id: UUID,
    admin: dict = Depends(get_current_admin),
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    o.id,
                    o.timestamp_seconds,
                    o.timestamp_display,
                    s.scene_number,
                    o.description,
                    o.entities,
                    o.evidence_type
                FROM observations o
                JOIN scenes s ON s.id = o.scene_id
                WHERE o.id = %s AND o.video_id = %s
                """,
                (observation_id, video_id),
            )

            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Observation not found",
        )

    return {
        "id": str(row[0]),
        "timestamp_seconds": float(row[1]),
        "timestamp": row[2],
        "scene_number": row[3],
        "description": row[4],
        "entities": row[5],
        "evidence_type": row[6],
    }
