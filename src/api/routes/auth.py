
import os

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from src.auth import (
    clear_session_cookie,
    create_session,
    generate_token,
    get_current_admin,
    hash_password,
    hash_token,
    require_csrf,
    set_session_cookie,
    verify_password,
)
from src.database import get_connection

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


@router.post("/setup")
def setup_admin():
    username = os.getenv("ADMIN_USERNAME")
    password = os.getenv("ADMIN_PASSWORD")

    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Administrator setup is not configured.",
        )

    if len(password) < 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ADMIN_PASSWORD must contain at least 12 characters.",
        )

    password_hash = hash_password(password)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            # Prevent concurrent setup requests from creating multiple admins.
            cursor.execute("SELECT pg_advisory_xact_lock(73190214);")

            cursor.execute("SELECT COUNT(*) FROM admin_users;")
            admin_count = cursor.fetchone()[0]

            if admin_count > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Administrator account has already been created.",
                )

            cursor.execute(
                """
                INSERT INTO admin_users (username, password_hash)
                VALUES (%s, %s)
                RETURNING id
                """,
                (username, password_hash),
            )

            admin_id = cursor.fetchone()[0]

    return {
        "message": "Administrator account created successfully.",
        "admin_id": str(admin_id),
    }


@router.post("/login")
def login(request: LoginRequest, response: Response):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, username, password_hash
                FROM admin_users
                WHERE username = %s
                """,
                (request.username,),
            )
            admin = cursor.fetchone()

    if admin is None or not verify_password(request.password, admin[2]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    session_token, csrf_token = create_session(str(admin[0]))

    set_session_cookie(response, session_token)

    return {
        "message": "Login successful.",
        "admin": {
            "id": str(admin[0]),
            "username": admin[1],
        },
        "csrf_token": csrf_token,
    }


@router.get("/me")
def get_session(admin: dict = Depends(get_current_admin)):
    return {
        "authenticated": True,
        "admin": admin,
    }


@router.get("/csrf")
def refresh_csrf_token(
    request: Request,
    admin: dict = Depends(get_current_admin),
):
    csrf_token = generate_token()
    csrf_token_hash = hash_token(csrf_token)

    session_id = request.state.admin_session_id

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE admin_sessions
                SET csrf_token_hash = %s,
                    last_seen_at = NOW()
                WHERE id = %s
                  AND revoked_at IS NULL
                  AND expires_at > NOW()
                """,
                (csrf_token_hash, session_id),
            )

            if cursor.rowcount != 1:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session is no longer valid.",
                )

    return {"csrf_token": csrf_token}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    admin: dict = Depends(require_csrf),
):
    session_id = request.state.admin_session_id

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE admin_sessions
                SET revoked_at = NOW()
                WHERE id = %s
                  AND revoked_at IS NULL
                """,
                (session_id,),
            )

    clear_session_cookie(response)

    return {"message": "Logout successful."}
