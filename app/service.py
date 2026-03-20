from __future__ import annotations

from io import BytesIO
from typing import TypedDict

import fitz
import pikepdf


class ProcessMeta(TypedDict):
    mode: str
    used_password: bool
    page_count: int


class PdfProcessingError(Exception):
    pass


def _decrypt_with_pikepdf(raw: bytes, student_id: str) -> tuple[bytes | None, bool]:
    if not student_id:
        return None, False

    try:
        with pikepdf.open(BytesIO(raw), password=student_id) as pdf:
            output = BytesIO()
            pdf.save(output)
            return output.getvalue(), True
    except pikepdf.PasswordError:
        return None, False
    except Exception:
        return None, False


def _rewrite_with_pymupdf(raw: bytes, student_id: str) -> tuple[bytes, bool, int]:
    source = fitz.open(stream=raw, filetype="pdf")
    used_password = False

    if source.needs_pass:
        if not student_id:
            raise PdfProcessingError("PDF is encrypted and no student ID password was provided.")
        if not source.authenticate(student_id):
            raise PdfProcessingError("PDF could not be unlocked with the student ID number.")
        used_password = True

    target = fitz.open()
    try:
        page_count = source.page_count
        if page_count == 0:
            raise PdfProcessingError("PDF has no pages.")

        matrix = fitz.Matrix(2, 2)
        for page in source:
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            img = pix.tobytes("png")
            new_page = target.new_page(width=pix.width, height=pix.height)
            new_page.insert_image(new_page.rect, stream=img)

        return target.tobytes(garbage=4, deflate=True), used_password, page_count
    finally:
        target.close()
        source.close()


def process_pdf(raw: bytes, student_id: str = "") -> tuple[bytes, ProcessMeta]:
    decrypted, used_password = _decrypt_with_pikepdf(raw, student_id)
    candidate = decrypted or raw

    processed, rewrite_used_password, page_count = _rewrite_with_pymupdf(candidate, student_id)
    return processed, {
        "mode": "rewrite",
        "used_password": used_password or rewrite_used_password,
        "page_count": page_count,
    }
