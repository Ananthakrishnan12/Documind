from pathlib import Path
from uuid import uuid4
import logging

from celery import group
from fastapi import (
    FastAPI,
    File,
    UploadFile,
    HTTPException,
    Request,
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings

from app.services.document_service import process_document

from app.database import (
    save_result,
    get_result,
    list_results
)

from app.redis_service import (
    check_redis_connection,
    set_document_status,
    get_document_status,
    cache_document_result,
    get_cached_document_result,
    set_batch_metadata,
    get_batch_metadata,
)

from app.tasks import process_document_task



logger = logging.getLogger(__name__)


# -----------------------------------
# Application Setup
# -----------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(
    title="DocuMind AI",
    version="2.0.0",
    description="AI-powered Document Processing Agent"
)

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.redis_url,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


ALLOWED_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg"
}

MAX_FILE_SIZE = (
    settings.max_file_size_mb * 1024 * 1024
)


# -----------------------------------
# Health Check
# -----------------------------------

@app.get("/health")
def health():

    try:

        redis_status = check_redis_connection()

        return {
            "status": "ok",
            "service": "DocuMind AI",
            "redis": "connected" if redis_status else "disconnected"
        }

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Redis connection unavailable."
        )


def _validate_and_save_upload(
    file: UploadFile,
    content: bytes,
) -> tuple[str, Path]:
    """Validate uploaded file metadata/size and persist it to UPLOAD_DIR."""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported content type for '{file.filename}'. Only PDF, PNG and JPEG files are supported."
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail=f"Uploaded file '{file.filename}' is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File '{file.filename}' exceeds the {settings.max_file_size_mb}MB limit."
        )

    suffix = Path(file.filename or "document").suffix.lower()
    if suffix not in {".pdf", ".png", ".jpg", ".jpeg"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension for '{file.filename}'."
        )

    document_id = str(uuid4())
    stored_path = UPLOAD_DIR / f"{document_id}{suffix}"
    stored_path.write_bytes(content)
    return document_id, stored_path


# -----------------------------------
# Upload and Process Document
# -----------------------------------

@app.post("/api/documents/process")
@limiter.limit(settings.rate_limit_single)
async def upload_and_process(
    request: Request,
    file: UploadFile = File(...)
):

    content = await file.read()
    document_id, stored_path = _validate_and_save_upload(file, content)

    try:

        # Step 1: Redis processing status
        set_document_status(
            document_id,
            "processing",
            "Document processing started."
        )

        # Step 2: OCR and AI workflow
        result = await process_document(
            document_id=document_id,
            file_path=stored_path,
            original_filename=file.filename or stored_path.name
        )

        # Step 3: Save permanent result in MongoDB
        save_result(result)

        # Step 4: Cache temporary result in Redis
        cache_document_result(
            document_id,
            result
        )

        # Step 5: Update Redis status
        set_document_status(
            document_id,
            result["status"],
            "Document processing completed."
        )

        return result

    except Exception as exc:

        # Log the original processing error
        logger.exception(
            "Invoice processing failed for document_id=%s",
            document_id
        )

        # Update Redis status without hiding the original error
        try:
            set_document_status(
                document_id,
                "failed",
                "Document processing failed."
            )
        except Exception:
            logger.exception(
                "Failed to update Redis status for document_id=%s",
                document_id
            )

        # Return an actual HTTP error response
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(exc)}"
        ) from exc


# -----------------------------------
# Batch Upload & Process (Up to 50 Invoices via Celery)
# -----------------------------------

@app.post("/api/documents/batch", status_code=202)
@limiter.limit(settings.rate_limit_batch)
async def upload_and_process_batch(
    request: Request,
    files: list[UploadFile] = File(...)
):
    if not files:
        raise HTTPException(
            status_code=400,
            detail="At least one file is required."
        )

    if len(files) > settings.max_batch_size:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum {settings.max_batch_size} files allowed per batch."
        )

    batch_id = str(uuid4())
    batch_documents = []
    task_signatures = []

    for file in files:
        content = await file.read()
        document_id, stored_path = _validate_and_save_upload(file, content)
        original_filename = file.filename or stored_path.name

        set_document_status(
            document_id,
            "queued",
            f"Queued in batch {batch_id}."
        )

        batch_documents.append({
            "document_id": document_id,
            "filename": original_filename
        })
        task_signatures.append(
            process_document_task.s(
                document_id=document_id,
                file_path=str(stored_path),
                original_filename=original_filename
            )
        )

    set_batch_metadata(batch_id, batch_documents)
    group(task_signatures).apply_async()

    return {
        "batch_id": batch_id,
        "status": "queued",
        "total_documents": len(batch_documents),
        "documents": batch_documents
    }


@app.get("/api/documents/batch/{batch_id}/status")
def get_batch_status(batch_id: str):
    batch_meta = get_batch_metadata(batch_id)

    if not batch_meta:
        raise HTTPException(
            status_code=404,
            detail="Batch not found or expired."
        )

    summary = {}
    documents = []

    for doc in batch_meta.get("documents", []):
        doc_id = doc["document_id"]
        doc_status = get_document_status(doc_id) or {
            "document_id": doc_id,
            "status": "unknown",
            "message": "Status not found or expired."
        }
        status_value = doc_status.get("status", "unknown")
        summary[status_value] = summary.get(status_value, 0) + 1
        documents.append({
            "document_id": doc_id,
            "filename": doc.get("filename"),
            "status": status_value,
            "message": doc_status.get("message", "")
        })

    in_progress = any(
        summary.get(state, 0) > 0
        for state in ("queued", "processing", "retrying")
    )

    return {
        "batch_id": batch_id,
        "status": "processing" if in_progress else "completed",
        "total": batch_meta.get("total", len(documents)),
        "summary": summary,
        "documents": documents
    }


# -----------------------------------
# Get All Documents
# -----------------------------------

@app.get("/api/documents")
def get_documents():

    return {
        "items": list_results()
    }


# -----------------------------------
# Get Document Status from Redis
# -----------------------------------

@app.get("/api/documents/{document_id}/status")
def get_document_processing_status(document_id: str):

    status = get_document_status(document_id)

    if not status:

        raise HTTPException(
            status_code=404,
            detail="Document status not found or expired."
        )

    return status


# -----------------------------------
# Get Document by ID
# Redis Cache -> MongoDB Fallback
# -----------------------------------

@app.get("/api/documents/{document_id}")
def get_document(document_id: str):

    # First check Redis
    cached_result = get_cached_document_result(
        document_id
    )

    if cached_result:

        return cached_result

    # If Redis cache misses, fetch from MongoDB
    result = get_result(document_id)

    if not result:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # Repopulate Redis cache
    cache_document_result(
        document_id,
        result
    )

    return result


# -----------------------------------
# View Original Document
# -----------------------------------

@app.get("/api/documents/{document_id}/source")
def get_source(document_id: str):

    for path in UPLOAD_DIR.glob(
        f"{document_id}.*"
    ):

        if path.is_file():

            return FileResponse(path)

    raise HTTPException(
        status_code=404,
        detail="Source document not found."
    )