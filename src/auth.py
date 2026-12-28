
import hashlib
import hmac
import os
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request, status

from src.database import get_connection


password_hasher = PasswordHasher()

SESSION_COOKIE_NAME = "surveillance_session"
SESSION_DURATION_HOURS = 8


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False


def generate_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(admin_user_id: str) -> tuple[str, str]:
    session_token = generate_token()
    csrf_token = generate_token()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO admin_sessions (
                    admin_user_id,
                    token_hash,
                    csrf_token_hash,
                    expires_at
                )
                VALUES (
                    %s,
                    %s,
                    %s,
                    NOW() + (%s * INTERVAL '1 hour')
                )
                """,
                (
                    admin_user_id,
                    hash_token(session_token),
                    hash_token(csrf_token),
                    SESSION_DURATION_HOURS,
                ),
            )

    return session_token, csrf_token


def get_current_admin(request: Request) -> dict:
    session_token = request.cookies.get(SESSION_COOKIE_NAME)

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    u.id,
                    u.username,
                    s.id,
                    s.csrf_token_hash
                FROM admin_sessions s
                JOIN admin_users u ON u.id = s.admin_user_id
                WHERE s.token_hash = %s
                  AND s.revoked_at IS NULL
                  AND s.expires_at > NOW()
                """,
                (hash_token(session_token),),
            )

            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid. Please log in again.",
        )

    request.state.admin_session_id = row[2]
    request.state.csrf_token_hash = row[3]

    return {
        "id": str(row[0]),
        "username": row[1],
    }


def require_csrf(
    request: Request,
    admin: dict = Depends(get_current_admin),
) -> dict:
    csrf_token = request.headers.get("X-CSRF-Token")

    if not csrf_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token is required.",
        )

    supplied_hash = hash_token(csrf_token)
    expected_hash = request.state.csrf_token_hash

    if not hmac.compare_digest(supplied_hash, expected_hash):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token.",
        )

    return admin


def set_session_cookie(response, session_token: str):
    secure_cookie = (
        os.getenv("COOKIE_SECURE", "false").lower() == "true"
    )

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=SESSION_DURATION_HOURS * 60 * 60,
        path="/",
    )


def clear_session_cookie(response):
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="lax",
        path="/",
    )
