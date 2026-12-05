
from typing import Optional, List
from pydantic import BaseModel, Field


class InvoiceData(BaseModel):
    document_type: str = "invoice"

    invoice_number: Optional[str] = None
    vendor_name: Optional[str] = None
    customer_name: Optional[str] = None

    invoice_date: Optional[str] = None
    due_date: Optional[str] = None

    currency: Optional[str] = "INR"

    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    total_amount: Optional[float] = None

    purchase_order_number: Optional[str] = None
    payment_terms: Optional[str] = None

    notes: Optional[str] = None


class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    status: str
    message: str


class ValidationResult(BaseModel):
    is_valid: bool
    issues: List[str] = Field(default_factory=list)
