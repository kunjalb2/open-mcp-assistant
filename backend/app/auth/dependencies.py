"""FastAPI dependencies for authentication."""

import logging
from typing import Optional

from fastapi import Depends, HTTPException, status, Cookie
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import config
from app.database.connection import get_db_context
from app.database.models import User
from app.auth.service import AuthService
from app.auth.models import TokenData

logger = logging.getLogger(__name__)

# HTTP Bearer token security
security = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    access_token: Optional[str] = Cookie(default=None, alias=config.COOKIE_NAME),
) -> Optional[User]:
    """Get the current user from JWT token (optional).

    This dependency will return None if no valid token is provided,
    making it useful for endpoints that work with or without authentication.

    Args:
        credentials: HTTP Bearer credentials (optional)
        access_token: Cookie-based access token (optional)

    Returns:
        User object if authenticated, None otherwise
    """
    # Try to get token from header or cookie
    token = None

    if credentials:
        token = credentials.credentials
    elif access_token:
        token = access_token

    if not token:
        return None

    # Decode token
    token_data = AuthService.decode_token(token)
    if not token_data:
        return None

    # Get user from database
    user = await AuthService.get_user_by_id(token_data.user_id)

    if not user or not user.is_active:
        return None

    return user


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    access_token: Optional[str] = Cookie(default=None, alias=config.COOKIE_NAME),
) -> User:
    """Get the current authenticated user (required).

    This dependency will raise an HTTPException if no valid token is provided.

    Args:
        credentials: HTTP Bearer credentials (optional)
        access_token: Cookie-based access token (optional)

    Returns:
        User object

    Raises:
        HTTPException: If not authenticated
    """
    # Try to get token from header or cookie
    token = None

    if credentials:
        token = credentials.credentials
    elif access_token:
        token = access_token

    if not token:
        logger.debug("No authentication token provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Decode token
    token_data = AuthService.decode_token(token)

    if not token_data:
        logger.debug("Invalid or expired token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    user = await AuthService.get_user_by_id(token_data.user_id)

    if not user:
        logger.warning(f"Token for non-existent user_id={token_data.user_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        logger.warning(f"Inactive user attempted access: {user.email}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    logger.debug(f"Authenticated user: {user.email} (ID: {user.id})")

    return user
