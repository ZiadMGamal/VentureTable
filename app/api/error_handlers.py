"""RFC 9457 Problem Details error handlers for FastAPI."""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
import logging

from app.api.schemas import ProblemDetails

logger = logging.getLogger(__name__)


def add_error_handlers(app: FastAPI):
    """Add RFC 9457 compliant error handlers to FastAPI app."""

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=ProblemDetails(
                type="https://venturetable.app/errors/validation-error",
                title="Validation Error",
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
                instance=str(request.url)
            ).model_dump()
        )

    @app.exception_handler(ValidationError)
    async def pydantic_validation_exception_handler(request: Request, exc: ValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=ProblemDetails(
                type="https://venturetable.app/errors/validation-error",
                title="Validation Error",
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
                instance=str(request.url)
            ).model_dump()
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        logger.error(f"Database integrity error: {exc}")
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=ProblemDetails(
                type="https://venturetable.app/errors/conflict",
                title="Conflict",
                status=status.HTTP_409_CONFLICT,
                detail="A resource with this identifier already exists",
                instance=str(request.url)
            ).model_dump()
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ProblemDetails(
                type="https://venturetable.app/errors/internal",
                title="Internal Server Error",
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred",
                instance=str(request.url)
            ).model_dump()
        )


class VentureTableError(Exception):
    """Base exception for VentureTable errors."""

    def __init__(self, title: str, detail: str, status_code: int = 400, type_url: str = ""):
        self.title = title
        self.detail = detail
        self.status_code = status_code
        self.type_url = type_url or f"https://venturetable.app/errors/{title.lower().replace(' ', '-')}"
        super().__init__(detail)


class NotFoundError(VentureTableError):
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            title="Not Found",
            detail=f"{resource} with identifier '{identifier}' not found",
            status_code=404,
            type_url="https://venturetable.app/errors/not-found"
        )


class ForbiddenError(VentureTableError):
    def __init__(self, detail: str = "Access denied"):
        super().__init__(
            title="Forbidden",
            detail=detail,
            status_code=403,
            type_url="https://venturetable.app/errors/forbidden"
        )


class UnauthorizedError(VentureTableError):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(
            title="Unauthorized",
            detail=detail,
            status_code=401,
            type_url="https://venturetable.app/errors/unauthorized"
        )

