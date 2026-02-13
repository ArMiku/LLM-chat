"""User service for authentication and user management."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from core.domain.user import User as DomainUser
from core.errors import InvalidCredentialsError, UserAlreadyExistsError, UserNotFoundError
from core.helper.auth import JWTHelper
from extensions.ext_redis import blacklist_token, is_token_blacklisted
from models.user import User as UserModel


class UserService:
    """Service for user authentication and management."""

    def __init__(self, db: Session, jwt_helper: JWTHelper) -> None:
        """
        Initialize user service.

        Args:
            db: Database session
            jwt_helper: JWT helper for token management
        """
        self.db = db
        self.jwt = jwt_helper

    def register(self, username: str, email: str | None, password: str) -> str:
        """
        Register a new user.

        Args:
            username: Username
            email: Email address (optional)
            password: Plain text password

        Returns:
            str: User ID

        Raises:
            UserAlreadyExistsError: If username or email already exists
        """
        # Check if username exists
        existing_user = self.db.query(UserModel).filter(UserModel.username == username).first()
        if existing_user:
            raise UserAlreadyExistsError(f"Username '{username}' already exists")

        # Check if email exists (if provided)
        if email:
            existing_email = self.db.query(UserModel).filter(UserModel.email == email).first()
            if existing_email:
                raise UserAlreadyExistsError(f"Email '{email}' already exists")

        # Create user
        user_id = str(uuid.uuid4())
        now = int(datetime.now().timestamp())

        user = UserModel(
            id=user_id,
            username=username,
            email=email,
            password_hash=DomainUser.hash_password(password),
            created_at=now,
            updated_at=now,
        )

        self.db.add(user)
        self.db.commit()

        return user_id

    def login(self, email: str, password: str) -> tuple[str, DomainUser]:
        """
        Login user and return JWT token with user info.

        Args:
            email: Email address
            password: Plain text password

        Returns:
            tuple[str, DomainUser]: JWT token and user domain model

        Raises:
            InvalidCredentialsError: If credentials are invalid
        """
        # Find user by email
        user_model = self.db.query(UserModel).filter(UserModel.email == email).first()
        if not user_model:
            raise InvalidCredentialsError("Invalid email or password")

        # Convert to domain model and verify password
        domain_user = self._to_domain(user_model)
        if not domain_user.verify_password(password):
            raise InvalidCredentialsError("Invalid email or password")

        # Generate JWT token
        token = self.jwt.create_token(user_id=domain_user.id, username=domain_user.username)
        return token, domain_user

    def logout(self, token: str) -> None:
        """
        Logout user by blacklisting token.

        Args:
            token: JWT token to blacklist
        """
        # Add token to blacklist with expiration matching token expiry
        expire_seconds = self.jwt.get_token_expire_seconds()
        blacklist_token(token, expire_seconds)

    def get_current_user(self, token: str) -> DomainUser:
        """
        Get current user from token.

        Args:
            token: JWT token

        Returns:
            DomainUser: User domain model

        Raises:
            InvalidCredentialsError: If token is blacklisted or user not found
        """
        # Check if token is blacklisted
        if is_token_blacklisted(token):
            raise InvalidCredentialsError("Token has been revoked")

        # Verify token and get payload
        payload = self.jwt.verify_token(token)
        user_id = payload.get("user_id")

        # Get user from database
        user_model = self.db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user_model:
            raise UserNotFoundError(f"User with ID '{user_id}' not found")

        return self._to_domain(user_model)

    def get_user_by_id(self, user_id: str) -> DomainUser:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            DomainUser: User domain model

        Raises:
            UserNotFoundError: If user not found
        """
        user_model = self.db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user_model:
            raise UserNotFoundError(f"User with ID '{user_id}' not found")

        return self._to_domain(user_model)

    def _to_domain(self, user_model: UserModel) -> DomainUser:
        """
        Convert database model to domain model.

        Args:
            user_model: User database model

        Returns:
            DomainUser: User domain model
        """
        return DomainUser(
            id=user_model.id,
            username=user_model.username,
            email=user_model.email,
            password_hash=user_model.password_hash,
            created_at=user_model.created_at,
            updated_at=user_model.updated_at,
        )
