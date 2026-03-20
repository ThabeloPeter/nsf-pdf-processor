from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse

from .service import PdfProcessingError, process_pdf

router = APIRouter()


@router.get("/health")
def health() -> JSONResponse:
    return JSONResponse({"ok": True})


@router.post("/rewrite-pdf")
async def rewrite_pdf(
    file: UploadFile = File(...),
    student_id: str = Form(default=""),
):
    if file.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=400, detail="File must be a PDF.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file.")

    try:
        processed, meta = process_pdf(raw, student_id=student_id.strip())
    except PdfProcessingError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail="PDF processing failed.") from error

    headers = {
        "X-NSF-Processed-Mode": meta["mode"],
        "X-NSF-Used-Password": str(meta["used_password"]).lower(),
        "X-NSF-Page-Count": str(meta["page_count"]),
    }
    filename = file.filename or "processed.pdf"
    headers["Content-Disposition"] = f'inline; filename="{filename}"'

    return StreamingResponse(iter([processed]), media_type="application/pdf", headers=headers)
