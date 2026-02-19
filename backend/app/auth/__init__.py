"""Authentication package for MCP chat application."""

from app.auth.models import (
    LoginRequest,
    RegisterRequest,
    AuthResponse,
    UserResponse,
    TokenData,
)
from app.auth.service import (
    AuthService,
    get_password_hash,
    verify_password,
)
from app.auth.dependencies import (
    get_current_user,
    get_current_user_optional,
)
from app.auth.router import auth_router

__all__ = [
    "LoginRequest",
    "RegisterRequest",
    "AuthResponse",
    "UserResponse",
    "TokenData",
    "AuthService",
    "get_password_hash",
    "verify_password",
    "get_current_user",
    "get_current_user_optional",
    "auth_router",
]
