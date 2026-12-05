import logging
from pathlib import Path

from app.celery_app import celery_app
from app.config import settings
from app.database import save_result
from app.redis_service import (
    cache_document_result,
    set_document_status,
)
from app.services.agent_workflow import run_document_workflow
from app.services.ocr_service import extract_text

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="process_document_task",
    rate_limit=settings.celery_task_rate_limit,
    max_retries=3,
)
def process_document_task(
    self,
    document_id: str,
    file_path: str,
    original_filename: str,
) -> dict:
    """Process a single document asynchronously in a Celery worker."""
    try:
        set_document_status(
            document_id,
            "processing",
            "Document processing started.",
        )

        raw_text, method = extract_text(Path(file_path))
        workflow_result = run_document_workflow(raw_text)

        result = {
            "document_id": document_id,
            "original_filename": original_filename,
            "extraction_method": method,
            "raw_text": raw_text,
            "extracted_data": workflow_result.get("extracted", {}),
            "validation_issues": workflow_result.get("validation_issues", []),
            "status": workflow_result.get("status", "needs_review"),
            "error": workflow_result.get("error"),
        }

        save_result(result)
        cache_document_result(document_id, result)
        set_document_status(
            document_id,
            result["status"],
            "Document processing completed.",
        )

        return {
            "document_id": document_id,
            "status": result["status"],
        }

    except Exception as exc:
        if self.request.retries < self.max_retries:
            countdown = min(2 ** self.request.retries * 5, 60)
            logger.warning(
                "Retrying document_id=%s in %ss (attempt %s/%s): %s",
                document_id,
                countdown,
                self.request.retries + 1,
                self.max_retries,
                exc,
            )
            set_document_status(
                document_id,
                "retrying",
                f"Retrying after error (attempt {self.request.retries + 1}).",
            )
            raise self.retry(exc=exc, countdown=countdown)

        logger.exception(
            "Celery task failed permanently for document_id=%s",
            document_id,
        )
        try:
            set_document_status(
                document_id,
                "failed",
                f"Document processing failed: {str(exc)}",
            )
        except Exception:
            logger.exception(
                "Failed to update Redis status for document_id=%s",
                document_id,
            )
        raise
