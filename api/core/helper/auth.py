"""JWT authentication helper."""

from datetime import datetime, timedelta

from jose import JWTError, jwt

from configs.config import get_settings
from core.errors import InvalidTokenError, TokenExpiredError

settings = get_settings()


class JWTHelper:
    """JWT token management helper."""

    def __init__(self) -> None:
        self.secret_key = settings.JWT_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.expire_minutes = settings.JWT_EXPIRE_MINUTES

    def create_token(self, user_id: str, username: str) -> str:
        """
        Create a JWT token for a user.

        Args:
            user_id: User ID
            username: Username

        Returns:
            str: JWT token
        """
        payload = {
            "user_id": user_id,
            "username": username,
            "exp": datetime.utcnow() + timedelta(minutes=self.expire_minutes),
            "iat": datetime.utcnow(),
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def verify_token(self, token: str) -> dict[str, str]:
        """
        Verify and decode a JWT token.

        Args:
            token: JWT token to verify

        Returns:
            dict: Decoded token payload

        Raises:
            TokenExpiredError: If token has expired
            InvalidTokenError: If token is invalid
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise TokenExpiredError("Token has expired")
        except JWTError:
            raise InvalidTokenError("Invalid token")

    def get_token_expire_seconds(self) -> int:
        """
        Get token expiration time in seconds.

        Returns:
            int: Expiration time in seconds
        """
        return self.expire_minutes * 60
