"""Authentication business logic."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ValidationError
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, verify_refresh_token
from app.models import User, UserRole


class AuthService:
    """Service for authentication operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def authenticate_user(self, email: str, password: str) -> User:
        """Authenticate user with email and password.

        Args:
            email: User email
            password: Plain text password

        Returns:
            User: Authenticated user

        Raises:
            AuthenticationError: If credentials are invalid
        """
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is None:
            raise AuthenticationError(detail="Invalid email or password")

        if not verify_password(password, user.hashed_password):
            raise AuthenticationError(detail="Invalid email or password")

        if not user.is_active:
            raise AuthenticationError(detail="User account is disabled")

        return user

    async def register_user(
        self,
        email: str,
        password: str,
        full_name: str,
        role: UserRole = UserRole.VIEWER,
        created_by: str | None = None,
    ) -> User:
        """Register a new user.

        Args:
            email: User email
            password: Plain text password
            full_name: User full name
            role: User role (default viewer)
            created_by: ID of user creating this account

        Returns:
            User: Created user

        Raises:
            ValidationError: If email already exists
        """
        result = await self.db.execute(select(User).where(User.email == email))
        existing_user = result.scalar_one_or_none()

        if existing_user is not None:
            raise ValidationError(detail="Email already registered")

        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role,
            created_by=created_by,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    def create_tokens(self, user: User) -> dict[str, str]:
        """Create access and refresh tokens for user.

        Args:
            user: User to create tokens for

        Returns:
            dict: Access token and refresh token
        """
        access_token = create_access_token(
            data={"sub": user.id, "role": user.role.value}
        )
        refresh_token = create_refresh_token(user.id)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    def verify_refresh(self, refresh_token: str) -> str:
        """Verify refresh token and return user_id.

        Args:
            refresh_token: Refresh token string

        Returns:
            str: User ID from token

        Raises:
            AuthenticationError: If token is invalid
        """
        payload = verify_refresh_token(refresh_token)
        if payload is None:
            raise AuthenticationError(detail="Invalid refresh token")
        return payload.get("sub")