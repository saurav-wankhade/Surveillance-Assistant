
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.auth import require_csrf
from src.agent.agent import ask_video
from src.agent.tools import create_conversation, save_chat_message
from src.database import get_connection

router = APIRouter(prefix="/api/v1/videos", tags=["AI Agent"])


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: UUID | None = None


class AnswerResponse(BaseModel):
    video_id: str
    conversation_id: str
    question: str
    answer: str


@router.post("/{video_id}/ask", response_model=AnswerResponse)
def ask_about_video(
    video_id: UUID,
    request: QuestionRequest,
    admin: dict = Depends(require_csrf),
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM videos WHERE id = %s;",
                (str(video_id),),
            )

            if cursor.fetchone() is None:
                raise HTTPException(404, "Video not found.")

            conversation_id = request.conversation_id

            if conversation_id:
                cursor.execute(
                    """
                    SELECT id FROM conversations
                    WHERE id = %s AND video_id = %s;
                    """,
                    (str(conversation_id), str(video_id)),
                )

                if cursor.fetchone() is None:
                    raise HTTPException(
                        404,
                        "Conversation not found for this video.",
                    )

    if conversation_id is None:
        conversation_id = UUID(create_conversation(str(video_id)))

    conversation_id_str = str(conversation_id)
    video_id_str = str(video_id)

    try:
        answer = ask_video(
            video_id=video_id_str,
            question=request.question,
            conversation_id=conversation_id_str,
        )

        save_chat_message(
            conversation_id_str,
            video_id_str,
            "user",
            request.question,
        )

        save_chat_message(
            conversation_id_str,
            video_id_str,
            "assistant",
            answer,
        )

        return AnswerResponse(
            video_id=video_id_str,
            conversation_id=conversation_id_str,
            question=request.question,
            answer=answer,
        )

    except Exception:
        raise HTTPException(
            500,
            "Unable to process the question.",
        )
