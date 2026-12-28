
import logging
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    HTTPException,
    UploadFile,
)

from src.database import get_connection
from src.video_processor import get_video_duration, process_video
from src.import_analysis import import_analysis


router = APIRouter(prefix="/api/v1/videos", tags=["Videos"])

UPLOAD_DIR = Path("videos/uploads")
OUTPUT_DIR = Path("output")

MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB


def process_uploaded_video(
    video_id: str,
    video_path: str,
    output_dir: str,
    duration: float,
):
    """Process an uploaded video and import its analysis."""

    try:
        print(f"Starting processing for video: {video_id}")

        # Run Gemini video analysis.
        process_video(
            video_path=Path(video_path),
            output_dir=Path(output_dir),
        )

        # Import the generated analysis into PostgreSQL.
        import_analysis(
            video_id=video_id,
            analysis_path=Path(output_dir) / "analysis.json",
            duration=duration,
        )

        print(f"Video processing completed: {video_id}")

    except Exception:
        logging.exception(
            "Video processing failed for video %s",
            video_id,
        )

        try:
            with get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE videos
                        SET processing_status = 'failed'
                        WHERE id = %s
                        """,
                        (UUID(video_id),),
                    )
        except Exception:
            logging.exception(
                "Could not update failed status for video %s",
                video_id,
            )


@router.get("/")
def list_videos():
    with get_connection() as connection:
        with connection.cursor() as cursor:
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
                ORDER BY created_at DESC
                """
            )

            rows = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "filename": row[1],
            "duration_seconds": float(row[2]),
            "video_summary": row[3],
            "processing_status": row[4],
            "created_at": row[5].isoformat(),
        }
        for row in rows
    ]


@router.post("/upload", status_code=202)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload an MP4 video and start background processing."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A filename is required.",
        )

    original_filename = Path(file.filename).name

    if Path(original_filename).suffix.lower() != ".mp4":
        raise HTTPException(
            status_code=400,
            detail="Only MP4 videos are supported.",
        )

    video_id = uuid4()

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    video_path = (
        UPLOAD_DIR / f"{video_id}_{original_filename}"
    )

    output_dir = OUTPUT_DIR / str(video_id)

    total_size = 0

    try:
        with video_path.open("wb") as destination:
            while True:
                chunk = await file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Video exceeds the 500 MB upload limit.",
                    )

                destination.write(chunk)

    except HTTPException:
        video_path.unlink(missing_ok=True)
        raise

    except Exception:
        video_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Unable to save the uploaded video.",
        )

    finally:
        await file.close()

    if total_size == 0:
        video_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail="The uploaded video is empty.",
        )

    # Validate the MP4 header and determine its duration.
    try:
        duration = get_video_duration(video_path)

    except Exception:
        video_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported MP4 video.",
        )

    # Create the video record before background processing.
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO videos (
                        id,
                        filename,
                        duration_seconds,
                        video_summary,
                        processing_status
                    )
                    VALUES (%s, %s, %s, %s, 'processing')
                    """,
                    (
                        video_id,
                        original_filename,
                        duration,
                        "Video processing in progress.",
                    ),
                )

    except Exception:
        video_path.unlink(missing_ok=True)

        logging.exception("Could not create video database record.")

        raise HTTPException(
            status_code=500,
            detail="Unable to register the uploaded video.",
        )

    # Start processing after returning the upload response.
    background_tasks.add_task(
        process_uploaded_video,
        str(video_id),
        str(video_path),
        str(output_dir),
        duration,
    )

    return {
        "message": "Video uploaded successfully. Processing started.",
        "video_id": str(video_id),
        "filename": original_filename,
        "duration_seconds": duration,
        "processing_status": "processing",
    }


@router.get("/{video_id}")
def get_video(video_id: UUID):
    with get_connection() as connection:
        with connection.cursor() as cursor:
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

            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Video not found",
        )

    return {
        "id": str(row[0]),
        "filename": row[1],
        "duration_seconds": float(row[2]),
        "video_summary": row[3],
        "processing_status": row[4],
        "created_at": row[5].isoformat(),
    }
