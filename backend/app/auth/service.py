"""Authentication service for user management and JWT tokens."""

import logging
from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import config
from app.database.connection import get_db_context
from app.database.models import User
from app.auth.models import TokenData, UserResponse

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Service for authentication operations."""

    @staticmethod
    def get_password_hash(password: str) -> str:
        """Hash a password.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against a hash.

        Args:
            plain_password: Plain text password
            hashed_password: Hashed password

        Returns:
            True if password matches
        """
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token.

        Args:
            data: Data to encode in the token
            expires_delta: Optional expiration time delta

        Returns:
            Encoded JWT token
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode.update({"exp": expire})

        encoded_jwt = jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)

        logger.debug(f"Created access token for user_id={data.get('sub')}")

        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> Optional[TokenData]:
        """Decode and verify a JWT token.

        Args:
            token: JWT token string

        Returns:
            TokenData if valid, None otherwise
        """
        try:
            payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])

            user_id: int = payload.get("sub")
            email: str = payload.get("email")

            if user_id is None or email is None:
                return None

            return TokenData(user_id=user_id, email=email)

        except JWTError as e:
            logger.debug(f"Failed to decode token: {e}")
            return None

    @staticmethod
    async def get_user_by_email(email: str) -> Optional[User]:
        """Get a user by email.

        Args:
            email: User's email address

        Returns:
            User object if found, None otherwise
        """
        async with get_db_context() as session:
            result = await session.execute(
                select(User).where(User.email == email)
            )
            return result.scalars().first()

    @staticmethod
    async def get_user_by_id(user_id: int) -> Optional[User]:
        """Get a user by ID.

        Args:
            user_id: User's ID

        Returns:
            User object if found, None otherwise
        """
        async with get_db_context() as session:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            return result.scalars().first()

    @staticmethod
    async def create_user(
        email: str,
        password: str,
        first_name: str,
        last_name: str,
    ) -> User:
        """Create a new user.

        Args:
            email: User's email address
            password: User's plain text password
            first_name: User's first name
            last_name: User's last name

        Returns:
            Created User object

        Raises:
            ValueError: If email already exists
        """
        async with get_db_context() as session:
            # Check if user already exists
            existing_user = await session.execute(
                select(User).where(User.email == email)
            )
            if existing_user.scalars().first():
                raise ValueError("Email already registered")

            # Create new user
            hashed_password = AuthService.get_password_hash(password)

            user = User(
                email=email,
                password_hash=hashed_password,
                first_name=first_name,
                last_name=last_name,
            )

            session.add(user)
            await session.commit()
            await session.refresh(user)

            logger.info(f"Created new user: {email} (ID: {user.id})")

            return user

    @staticmethod
    async def authenticate_user(email: str, password: str) -> Optional[User]:
        """Authenticate a user with email and password.

        Args:
            email: User's email address
            password: User's plain text password

        Returns:
            User object if authenticated, None otherwise
        """
        user = await AuthService.get_user_by_email(email)

        if not user:
            return None

        if not AuthService.verify_password(password, user.password_hash):
            return None

        if not user.is_active:
            logger.warning(f"Attempted login to inactive account: {email}")
            return None

        logger.info(f"Authenticated user: {email} (ID: {user.id})")

        return user

    @staticmethod
    def user_to_response(user: User) -> UserResponse:
        """Convert a User model to UserResponse.

        Args:
            user: User model

        Returns:
            UserResponse object
        """
        return UserResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            full_name=user.full_name,
            created_at=user.created_at,
            is_active=user.is_active,
        )


# Convenience functions
def get_password_hash(password: str) -> str:
    """Hash a password."""
    return AuthService.get_password_hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    return AuthService.verify_password(plain_password, hashed_password)
