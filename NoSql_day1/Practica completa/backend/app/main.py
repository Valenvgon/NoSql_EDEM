"""FastAPI application for the EDEM NoSQL message board."""

import logging
import os
from functools import lru_cache
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from google.api_core.exceptions import GoogleAPICallError

from app.firestore_service import FirestoreService
from app.models import Category, MessageCreate, MessageListResponse, MessageResponse, MessageUpdate

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)


def get_cors_origins() -> list[str]:
    """Parse a comma-separated allowlist. '*' is useful only for this public lab."""
    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:8080")
    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


@lru_cache
def get_service() -> FirestoreService:
    collection_name = os.getenv("FIRESTORE_COLLECTION", "messages")
    return FirestoreService(collection_name)


def api_error(status_code: int, code: str, message: str, details: Any = None) -> HTTPException:
    payload: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        payload["details"] = details
    return HTTPException(status_code=status_code, detail=payload)


app = FastAPI(
    title="EDEM NoSQL Message Board API",
    version="1.0.0",
    description="API educativa: Cloud Run accede a Firestore; el navegador no lo hace directamente.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {"location": list(error["loc"]), "message": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "validation_error",
                "message": "La solicitud no es válida.",
                "details": details,
            }
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if not isinstance(detail, dict):
        detail = {"code": "http_error", "message": str(detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": detail})


@app.exception_handler(GoogleAPICallError)
async def firestore_exception_handler(_: Request, exc: GoogleAPICallError) -> JSONResponse:
    logger.exception("Firestore no está disponible: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "error": {
                "code": "firestore_unavailable",
                "message": "Firestore no está disponible temporalmente.",
            }
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Cheap health endpoint: it confirms the API process, not a Firestore query."""
    return {
        "status": "ok",
        "service": "edem-nosql-message-board",
        "firestore_collection": os.getenv("FIRESTORE_COLLECTION", "messages"),
    }


@app.post("/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def create_message(payload: MessageCreate, service: FirestoreService = Depends(get_service)) -> dict[str, Any]:
    logger.info("Creating message for student=%s", payload.student_name)
    created = service.create(payload.model_dump(mode="json"))
    # A just-created document is expected to exist. This guard handles a rare
    # transport failure between the write and confirmation read.
    if created is None:
        raise api_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "write_not_confirmed",
            "No se ha podido confirmar la creación del mensaje.",
        )
    return created


@app.get("/messages", response_model=MessageListResponse)
def list_messages(
    category: Category | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    service: FirestoreService = Depends(get_service),
) -> dict[str, Any]:
    messages = service.list(category.value if category else None, limit)
    return {"messages": messages, "count": len(messages)}


@app.get("/messages/{message_id}", response_model=MessageResponse)
def get_message(message_id: str, service: FirestoreService = Depends(get_service)) -> dict[str, Any]:
    message = service.get(message_id)
    if message is None:
        raise api_error(status.HTTP_404_NOT_FOUND, "message_not_found", "No existe un mensaje con ese ID.")
    return message


@app.patch("/messages/{message_id}", response_model=MessageResponse)
def update_message(
    message_id: str,
    payload: MessageUpdate,
    service: FirestoreService = Depends(get_service),
) -> dict[str, Any]:
    logger.info("Updating message id=%s", message_id)
    updated = service.update(message_id, payload.model_dump(exclude_unset=True, mode="json"))
    if updated is None:
        raise api_error(status.HTTP_404_NOT_FOUND, "message_not_found", "No existe un mensaje con ese ID.")
    return updated


@app.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(message_id: str, service: FirestoreService = Depends(get_service)) -> Response:
    logger.info("Deleting message id=%s", message_id)
    if not service.delete(message_id):
        raise api_error(status.HTTP_404_NOT_FOUND, "message_not_found", "No existe un mensaje con ese ID.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
