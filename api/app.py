"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from configs.config import get_settings
from controllers.schemas.common import ApiResponse
from controllers.v1 import chat, conversation, dataset, model, user
from core.errors import AuthenticationError, DomainError
from core.logger import logError, logException, logInfo, logInfoC

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logInfoC("=" * 60)
    logInfo("Starting Knowledge Chat API...")
    logInfo(f"Environment: {settings.APP_ENV}")
    logInfo(f"Debug mode: {settings.APP_DEBUG}")
    logInfoC("=" * 60)
    yield
    # Shutdown
    logInfo("Shutting down Knowledge Chat API...")


# Create FastAPI application
app = FastAPI(
    title="Knowledge Chat API",
    description="Knowledge base chat backend with RAG capabilities",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    """
    Handle domain layer exceptions.

    Args:
        request: HTTP request
        exc: Domain exception

    Returns:
        JSONResponse: Error response
    """
    logError(f"Domain error: {str(exc)} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ApiResponse.error(code=400, message=str(exc)).model_dump(),
    )


@app.exception_handler(AuthenticationError)
async def auth_error_handler(request: Request, exc: AuthenticationError) -> JSONResponse:
    """
    Handle authentication exceptions.

    Args:
        request: HTTP request
        exc: Authentication exception

    Returns:
        JSONResponse: Error response
    """
    logError(f"Authentication error: {str(exc)} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=ApiResponse.error(code=401, message=str(exc)).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Handle request validation errors.

    Args:
        request: HTTP request
        exc: Validation exception

    Returns:
        JSONResponse: Error response
    """
    logError(f"Validation error: {exc.errors()} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ApiResponse.error(code=400, message="Invalid request parameters").model_dump(),
    )


@app.exception_handler(Exception)
async def general_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handle general exceptions.

    Args:
        request: HTTP request
        exc: Exception

    Returns:
        JSONResponse: Error response
    """
    logException(f"Unhandled exception: {str(exc)} - Path: {request.url.path}")

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ApiResponse.error(code=500, message="Internal server error").model_dump(),
    )


# Register routers
app.include_router(user.router, prefix="/api/v1")
app.include_router(conversation.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(dataset.router, prefix="/api/v1")
app.include_router(model.router, prefix="/api/v1")


# Health check endpoint
@app.get("/health")
async def health_check() -> dict[str, str]:
    """
    Health check endpoint.

    Returns:
        dict: Health status
    """
    return {"status": "healthy"}


# Root endpoint
@app.get("/")
async def root() -> dict[str, str]:
    """
    Root endpoint.

    Returns:
        dict: Welcome message
    """
    return {"message": "Knowledge Chat API", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn
    import sys
    
    # 禁用 Python 输出缓冲
    sys.stdout.reconfigure(line_buffering=True)

    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.APP_DEBUG,
        log_level="info" if settings.APP_DEBUG else "warning",
        timeout_keep_alive=300,
        limit_concurrency=1000,
        # 禁用访问日志缓冲
        access_log=True,
    )
