"""FastAPI router for authentication endpoints."""

import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.config import config
from app.auth.models import LoginRequest, RegisterRequest, AuthResponse, UserResponse
from app.auth.service import AuthService
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.database.models import User

logger = logging.getLogger(__name__)

# Create router
auth_router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@auth_router.post(
    "/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
async def register(request: RegisterRequest) -> AuthResponse:
    """Register a new user.

    Creates a new user account and returns an access token.

    Args:
        request: Registration request with email, password, first_name, last_name

    Returns:
        AuthResponse with access token and user data

    Raises:
        HTTPException: If email already exists
    """
    logger.info(f"Registration attempt: {request.email}")

    try:
        user = await AuthService.create_user(
            email=request.email,
            password=request.password,
            first_name=request.first_name,
            last_name=request.last_name,
        )

        # Create access token
        access_token = AuthService.create_access_token(
            data={"sub": str(user.id), "email": user.email},
            expires_delta=timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES),
        )

        logger.info(f"User registered successfully: {user.email} (ID: {user.id})")

        # Create response with cookie
        response = AuthResponse(
            access_token=access_token,
            token_type="bearer",
            user=AuthService.user_to_response(user),
        )

        # Note: We'll set the cookie in the route handler
        return response

    except ValueError as e:
        logger.warning(f"Registration failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@auth_router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, response: Response) -> AuthResponse:
    """Login with email and password.

    Authenticates a user and returns an access token.

    Args:
        request: Login request with email and password
        response: FastAPI response object for setting cookies

    Returns:
        AuthResponse with access token and user data

    Raises:
        HTTPException: If credentials are invalid
    """
    logger.info(f"Login attempt: {request.email}")

    user = await AuthService.authenticate_user(request.email, request.password)

    if not user:
        logger.warning(f"Failed login attempt: {request.email}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create access token
    access_token = AuthService.create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    logger.info(f"User logged in successfully: {user.email} (ID: {user.id})")

    # Set httpOnly cookie
    response.set_cookie(
        key=config.COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=False,  # Set to True in production with HTTPS
        samesite="lax",
        max_age=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )

    return AuthResponse(
        access_token=access_token,
        token_type="bearer",
        user=AuthService.user_to_response(user),
    )


@auth_router.post("/logout")
async def logout(response: Response) -> dict:
    """Logout the current user.

    Clears the authentication cookie.

    Args:
        response: FastAPI response object for clearing cookies

    Returns:
        Success message
    """
    response.delete_cookie(key=config.COOKIE_NAME)

    logger.info("User logged out")

    return {"message": "Successfully logged out"}


@auth_router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Get the current authenticated user's information.

    Args:
        current_user: Current authenticated user (from dependency)

    Returns:
        UserResponse with current user data

    Raises:
        HTTPException: If not authenticated
    """
    return AuthService.user_to_response(current_user)


@auth_router.post("/token", response_model=AuthResponse)
async def login_for_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    response: Response = None,
) -> AuthResponse:
    """OAuth2 compatible token endpoint for login.

    This endpoint is compatible with OAuth2 password flow and can be used
    with FastAPI's OAuth2PasswordRequestForm.

    Args:
        form_data: OAuth2 password form data (username=email, password)
        response: FastAPI response object for setting cookies

    Returns:
        AuthResponse with access token and user data

    Raises:
        HTTPException: If credentials are invalid
    """
    # OAuth2 uses 'username' field, but we use email
    logger.info(f"Token login attempt: {form_data.username}")

    user = await AuthService.authenticate_user(form_data.username, form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = AuthService.create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    if response:
        response.set_cookie(
            key=config.COOKIE_NAME,
            value=access_token,
            httponly=True,
            secure=False,
            samesite="lax",
            max_age=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    return AuthResponse(
        access_token=access_token,
        token_type="bearer",
        user=AuthService.user_to_response(user),
    )
