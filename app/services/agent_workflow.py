from typing import TypedDict

from langgraph.graph import StateGraph, END

from langchain_openai import ChatOpenAI

from app.config import settings
from app.schemas import InvoiceData


# -----------------------------------
# Workflow State
# -----------------------------------

class DocumentState(TypedDict, total=False):

    raw_text: str
    extracted: dict
    validation_issues: list[dict]
    status: str
    error: str


# -----------------------------------
# LLM Configuration
# -----------------------------------

def get_llm():

    if not settings.openai_api_key:

        raise RuntimeError(
            "OPENAI_API_KEY is missing."
        )

    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0
    )


# -----------------------------------
# Agent 1: Information Extraction
# -----------------------------------

def extract_invoice_node(state: DocumentState) -> dict:

    raw_text = state.get("raw_text", "")

    if not raw_text.strip():

        return {
            "extracted": InvoiceData(
                document_type="other"
            ).model_dump(),

            "status": "needs_review",

            "error": "No readable text was found."
        }

    structured_llm = get_llm().with_structured_output(
        InvoiceData
    )

    prompt = f"""
    You are an intelligent document processing agent.

    Extract invoice information from the supplied text.

    Rules:
    1. Never invent missing information.
    2. Use null for missing or unreadable fields.
    3. Preserve invoice numbers exactly.
    4. Extract dates accurately.
    5. Return numeric amounts without currency symbols.
    6. Identify invoice or other document.
    7. Record ambiguities in notes.

    DOCUMENT TEXT:

    {raw_text[:30000]}
    """

    result = structured_llm.invoke(prompt)

    return {
        "extracted": result.model_dump(),
        "status": "extracted"
    }


# -----------------------------------
# Agent 2: Validation
# -----------------------------------

def validate_node(state: DocumentState) -> dict:

    extracted_data = state.get("extracted", {})

    validation_issues = []

    document_type = (
        extracted_data.get("document_type") or ""
    ).strip().lower()

    if document_type != "invoice":
        validation_issues.append({
            "field": "document_type",
            "message": "Document is not identified as an invoice.",
            "severity": "warning"
        })

    required_fields = [
        "invoice_number",
        "vendor_name",
        "invoice_date",
        "total_amount"
    ]

    for field in required_fields:

        if extracted_data.get(field) in (None, ""):

            validation_issues.append({
                "field": field,
                "message": f"{field} is missing or unreadable.",
                "severity": "warning"
            })

    subtotal = extracted_data.get("subtotal")
    tax = extracted_data.get("tax_amount")
    total = extracted_data.get("total_amount")

    if all(
        isinstance(value, (int, float))
        for value in (subtotal, tax, total)
    ):

        if abs((subtotal + tax) - total) > 1.0:

            validation_issues.append({
                "field": "total_amount",
                "message": "Subtotal plus tax does not match total.",
                "severity": "warning"
            })

    status = (
        "needs_review"
        if validation_issues
        else "ready_for_approval"
    )

    return {
        "validation_issues": validation_issues,
        "status": status
    }


# -----------------------------------
# Build Workflow
# -----------------------------------

def build_workflow():

    graph = StateGraph(DocumentState)

    graph.add_node(
        "extract_invoice",
        extract_invoice_node
    )

    graph.add_node(
        "validate",
        validate_node
    )

    graph.set_entry_point("extract_invoice")

    graph.add_edge(
        "extract_invoice",
        "validate"
    )

    graph.add_edge(
        "validate",
        END
    )

    return graph.compile()


workflow = build_workflow()


# -----------------------------------
# Execute Workflow
# -----------------------------------

def run_document_workflow(raw_text: str) -> dict:

    return workflow.invoke({
        "raw_text": raw_text
    })