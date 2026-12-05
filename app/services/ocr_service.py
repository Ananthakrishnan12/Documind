
from pathlib import Path

import fitz
import pytesseract
from PIL import Image


def extract_text(file_path: Path) -> tuple[str, str]:
    """
    Extract text from PDF and image files.
    Returns:
        raw_text: Extracted document text
        method: Extraction method used
    """

    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        raw_text, method = extract_text_from_pdf(path)
        return raw_text, method

    if extension in [".png", ".jpg", ".jpeg"]:
        raw_text = extract_text_from_image(path)
        return raw_text, "tesseract"

    raise ValueError(f"Unsupported file type: {extension}")


def extract_text_from_pdf(file_path: Path) -> tuple[str, str]:
    extracted_text = []
    used_ocr = False

    with fitz.open(file_path) as pdf:
        for page in pdf:
            page_text = page.get_text("text").strip()

            if page_text:
                extracted_text.append(page_text)
            else:
                # OCR for scanned PDF pages
                used_ocr = True

                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2)
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                page_text = pytesseract.image_to_string(image)
                extracted_text.append(page_text)

    method = "pymupdf+tesseract" if used_ocr else "pymupdf"

    return "\n".join(extracted_text).strip(), method


def extract_text_from_image(file_path: Path) -> str:
    image = Image.open(file_path)

    return pytesseract.image_to_string(image).strip()
