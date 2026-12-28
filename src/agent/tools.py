
from src.database import get_connection


def _fetch_one(cursor):
    row = cursor.fetchone()
    if row is None:
        return None

    columns = [column.name for column in cursor.description]
    return dict(zip(columns, row))


def _fetch_all(cursor):
    rows = cursor.fetchall()
    columns = [column.name for column in cursor.description]

    return [
        dict(zip(columns, row))
        for row in rows
    ]


def get_video_context(video_id: str):
    """Retrieve basic information about a processed video."""

    query = """
        SELECT
            id,
            filename,
            duration_seconds,
            video_summary,
            processing_status
        FROM videos
        WHERE id = %s;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (video_id,))
            return _fetch_one(cursor)


def search_observations(
    video_id: str,
    keyword: str | None = None,
    scene_number: int | None = None,
    start_seconds: float | None = None,
    end_seconds: float | None = None,
    limit: int = 20,
):
    """Search timestamped observations from a video."""

    query = """
        SELECT
            o.id,
            s.scene_number,
            o.timestamp_seconds,
            o.timestamp_display,
            o.description,
            o.entities,
            o.evidence_type
        FROM observations o
        JOIN scenes s ON s.id = o.scene_id
        WHERE o.video_id = %s
    """

    params = [video_id]

    if keyword:
        query += """
            AND (
                o.description ILIKE %s
                OR o.entities::text ILIKE %s
            )
        """
        search_term = f"%{keyword}%"
        params.extend([search_term, search_term])

    if scene_number is not None:
        query += " AND s.scene_number = %s"
        params.append(scene_number)

    if start_seconds is not None:
        query += " AND o.timestamp_seconds >= %s"
        params.append(start_seconds)

    if end_seconds is not None:
        query += " AND o.timestamp_seconds <= %s"
        params.append(end_seconds)

    limit = max(1, min(limit, 100))

    query += """
        ORDER BY o.timestamp_seconds, o.id
        LIMIT %s;
    """
    params.append(limit)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return _fetch_all(cursor)


def search_events(
    video_id: str,
    keyword: str | None = None,
    concern_level: str | None = None,
    category: str | None = None,
    limit: int = 20,
):
    """Search detected events from a video."""

    query = """
        SELECT
            e.id,
            s.scene_number,
            e.start_seconds,
            e.end_seconds,
            e.category,
            e.description,
            e.entities,
            e.concern_level
        FROM events e
        JOIN scenes s ON s.id = e.scene_id
        WHERE e.video_id = %s
    """

    params = [video_id]

    if keyword:
        query += """
            AND (
                e.description ILIKE %s
                OR e.entities::text ILIKE %s
            )
        """
        search_term = f"%{keyword}%"
        params.extend([search_term, search_term])

    if concern_level:
        query += " AND e.concern_level = %s"
        params.append(concern_level)

    if category:
        query += " AND e.category ILIKE %s"
        params.append(f"%{category}%")

    limit = max(1, min(limit, 100))

    query += """
        ORDER BY e.start_seconds, e.id
        LIMIT %s;
    """
    params.append(limit)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return _fetch_all(cursor)


def get_event_evidence(video_id: str, event_id: str):
    """Retrieve observations supporting a particular event."""

    query = """
        SELECT
            e.id AS event_id,
            e.description AS event_description,
            e.start_seconds,
            e.end_seconds,
            e.concern_level,
            o.id AS observation_id,
            o.timestamp_seconds,
            o.timestamp_display,
            o.description AS observation_description,
            o.evidence_type
        FROM events e
        JOIN event_observations eo
            ON eo.event_id = e.id
        JOIN observations o
            ON o.id = eo.observation_id
        WHERE e.video_id = %s
          AND e.id = %s
        ORDER BY o.timestamp_seconds, o.id;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (video_id, event_id))
            return _fetch_all(cursor)


def create_conversation(video_id: str):
    """Create a new conversation associated with a video."""

    query = """
        INSERT INTO conversations (video_id)
        VALUES (%s)
        RETURNING id;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (video_id,))
            return str(cursor.fetchone()[0])


def get_conversation_history(
    conversation_id: str,
    video_id: str,
    limit: int = 20,
):
    """Retrieve recent messages from a conversation."""

    query = """
        SELECT role, content
        FROM chat_messages
        WHERE conversation_id = %s
          AND video_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (conversation_id, video_id, limit),
            )
            rows = cursor.fetchall()

    # Return messages in chronological order.
    return [
        {"role": row[0], "content": row[1]}
        for row in reversed(rows)
    ]


def save_chat_message(
    conversation_id: str,
    video_id: str,
    role: str,
    content: str,
):
    """Save a user or assistant message."""

    query = """
        INSERT INTO chat_messages (
            conversation_id,
            video_id,
            role,
            content
        )
        VALUES (%s, %s, %s, %s);
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (conversation_id, video_id, role, content),
            )

            cursor.execute(
                """
                UPDATE conversations
                SET updated_at = NOW()
                WHERE id = %s AND video_id = %s;
                """,
                (conversation_id, video_id),
            )
