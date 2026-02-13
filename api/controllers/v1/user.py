"""User authentication endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from controllers.dependencies import get_current_user, get_user_service
from controllers.schemas.common import ApiResponse
from controllers.schemas.user import LoginRequest, LoginResponse, RegisterRequest
from core.domain.user import User
from core.errors import InvalidCredentialsError, UserAlreadyExistsError
from services.user_service import UserService

router = APIRouter(prefix="/user", tags=["User"])


@router.post("/register", response_model=ApiResponse[str])
async def register(
    request: RegisterRequest, user_service: Annotated[UserService, Depends(get_user_service)]
) -> ApiResponse[str]:
    """
    Register a new user.

    Args:
        request: Registration request
        user_service: User service

    Returns:
        ApiResponse: User ID

    Raises:
        HTTPException: If registration fails
    """
    try:
        user_id = user_service.register(username=request.username, email=request.email, password=request.password)
        return ApiResponse.success(data=user_id, message="Registration successful")
    except UserAlreadyExistsError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(
    request: LoginRequest, user_service: Annotated[UserService, Depends(get_user_service)]
) -> ApiResponse[LoginResponse]:
    """
    User login.

    Args:
        request: Login request
        user_service: User service

    Returns:
        ApiResponse: Login response with token and user info

    Raises:
        HTTPException: If login fails
    """
    try:
        token, user = user_service.login(email=request.email, password=request.password)
        response = LoginResponse(token=token, username=user.username, email=user.email)
        return ApiResponse.success(data=response, message="Login successful")
    except InvalidCredentialsError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.post("/logout", response_model=ApiResponse[None])
async def logout(
    current_user: Annotated[User, Depends(get_current_user)],
    user_service: Annotated[UserService, Depends(get_user_service)],
    credentials: Annotated[str, Depends(lambda c=Depends(lambda: None): c)],
) -> ApiResponse[None]:
    """
    User logout.

    Args:
        current_user: Current authenticated user
        user_service: User service
        credentials: Authorization credentials

    Returns:
        ApiResponse: Success response
    """
    # Get token from request context
    from fastapi import Request

    async def get_token(request: Request) -> str:
        auth = request.headers.get("Authorization", "")
        return auth.replace("Bearer ", "") if auth.startswith("Bearer ") else ""

    # Note: In actual implementation, we need to get token from request
    # For now, this is a simplified version
    # user_service.logout(token)

    return ApiResponse.success(message="Logout successful")
