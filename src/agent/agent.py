
import os
from uuid import UUID
from decimal import Decimal
from datetime import date, datetime

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.agent.tools import get_conversation_history
from src.agent.prompts import SYSTEM_PROMPT
from src.agent.tools import (
    get_video_context,
    search_observations,
    search_events,
    get_event_evidence,
)

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
QA_MODEL = os.getenv("GEMINI_QA_MODEL")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

if not QA_MODEL:
    raise ValueError("GEMINI_QA_MODEL is missing from .env")

client = genai.Client(api_key=API_KEY)


# Convert database values into JSON-compatible values.
def make_json_safe(value):
    if isinstance(value, dict):
        return {key: make_json_safe(item) for key, item in value.items()}

    if isinstance(value, list):
        return [make_json_safe(item) for item in value]

    if isinstance(value, (UUID, Decimal)):
        return str(value) if isinstance(value, UUID) else float(value)

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    return value


# Gemini function declarations.
TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_video_context",
        description="Retrieve the basic metadata and summary of a video.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "video_id": types.Schema(type=types.Type.STRING),
            },
            required=["video_id"],
        ),
    ),
    types.FunctionDeclaration(
        name="search_observations",
        description="Search timestamped observations in a video. Use this to find what was directly observed.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "video_id": types.Schema(type=types.Type.STRING),
                "keyword": types.Schema(type=types.Type.STRING),
                "scene_number": types.Schema(type=types.Type.INTEGER),
                "start_seconds": types.Schema(type=types.Type.NUMBER),
                "end_seconds": types.Schema(type=types.Type.NUMBER),
                "limit": types.Schema(type=types.Type.INTEGER),
            },
            required=["video_id"],
        ),
    ),
    types.FunctionDeclaration(
        name="search_events",
        description="Search detected events using keywords, categories, or concern levels.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "video_id": types.Schema(type=types.Type.STRING),
                "keyword": types.Schema(type=types.Type.STRING),
                "concern_level": types.Schema(type=types.Type.STRING),
                "category": types.Schema(type=types.Type.STRING),
                "limit": types.Schema(type=types.Type.INTEGER),
            },
            required=["video_id"],
        ),
    ),
    types.FunctionDeclaration(
        name="get_event_evidence",
        description="Retrieve the observations supporting a specific event.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "video_id": types.Schema(type=types.Type.STRING),
                "event_id": types.Schema(type=types.Type.STRING),
            },
            required=["video_id", "event_id"],
        ),
    ),
]


# Map Gemini function calls to our database functions.
TOOL_FUNCTIONS = {
    "get_video_context": get_video_context,
    "search_observations": search_observations,
    "search_events": search_events,
    "get_event_evidence": get_event_evidence,
}



def ask_video(
    video_id: str,
    question: str,
    conversation_id: str | None = None,
) -> str:
    """Answer questions using video evidence and conversation history."""

    contents = []

    # Load previous messages when continuing a conversation.
    if conversation_id:
        history = get_conversation_history(
            conversation_id=conversation_id,
            video_id=video_id,
            limit=20,
        )

        for message in history:
            role = "model" if message["role"] == "assistant" else "user"

            contents.append(
                types.Content(
                    role=role,
                    parts=[
                        types.Part.from_text(text=message["content"])
                    ],
                )
            )

    # Add the current question.
    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        f"VIDEO ID: {video_id}\n"
                        f"QUESTION: {question}"
                    )
                )
            ],
        )
    )

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
        temperature=0.2,
    )

    for _ in range(5):
        response = client.models.generate_content(
            model=QA_MODEL,
            contents=contents,
            config=config,
        )

        candidate = response.candidates[0]
        contents.append(candidate.content)

        function_calls = response.function_calls

        if not function_calls:
            return response.text or "I couldn't generate an answer."

        function_responses = []

        for function_call in function_calls:
            function_name = function_call.name
            arguments = dict(function_call.args or {})

            # Restrict all database queries to the requested video.
            arguments["video_id"] = video_id

            function = TOOL_FUNCTIONS.get(function_name)

            if function is None:
                result = {"error": "Unknown database function."}
            else:
                try:
                    result = function(**arguments)
                    result = make_json_safe(result)
                except Exception:
                    result = {
                        "error": "The database query could not be completed."
                    }

            function_responses.append(
                types.Part.from_function_response(
                    name=function_name,
                    response={"result": result},
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=function_responses,
            )
        )

    return "I couldn't complete the database retrieval needed to answer."
