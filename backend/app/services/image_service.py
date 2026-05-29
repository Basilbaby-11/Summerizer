"""Image processing: OCR extraction and AI description."""

import io

from fastapi import HTTPException, UploadFile, status
from PIL import Image

from app.services.ai_service import ai_service

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def extract_ocr_text(image_bytes: bytes) -> str:
    """Extract text from image using pytesseract OCR."""
    try:
        import pytesseract

        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        return text.strip()
    except ImportError:
        # Fallback if pytesseract is not installed
        return ""
    except Exception:
        return ""


async def process_image_upload(file: UploadFile) -> dict:
    """Upload image, run OCR, and generate AI description."""
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No filename provided")

    ext = "." + file.filename.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    image_bytes = await file.read()
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image must be under 10 MB")

    ocr_text = extract_ocr_text(image_bytes)
    description = await ai_service.describe_image(image_bytes, ocr_text)

    return {
        "filename": file.filename,
        "ocr_text": ocr_text or "No text detected via OCR.",
        "description": description,
    }
