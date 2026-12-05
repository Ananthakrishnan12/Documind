from pathlib import Path

from app.services.ocr_service import extract_text

from app.services.agent_workflow import (
    run_document_workflow
)


async def process_document(
    document_id: str,
    file_path: Path,
    original_filename: str
) -> dict:

    # Step 1: OCR
    raw_text, method = extract_text(file_path)

    # Step 2: AI agent workflow
    workflow_result = run_document_workflow(raw_text)

    # Step 3: Prepare response
    result = {

        "document_id": document_id,

        "original_filename": original_filename,

        "extraction_method": method,

        "raw_text": raw_text,

        "extracted_data": workflow_result.get(
            "extracted", {}
        ),

        "validation_issues": workflow_result.get(
            "validation_issues", []
        ),

        "status": workflow_result.get(
            "status", "needs_review"
        ),

        "error": workflow_result.get("error")

    }

    return result