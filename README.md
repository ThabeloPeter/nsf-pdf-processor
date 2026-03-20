# NSF PDF Processor

Standalone Python API for rewriting uploaded PDFs before merge.

## Endpoints

- `GET /health`
- `POST /rewrite-pdf`

`/rewrite-pdf` accepts:
- `file`: PDF file
- `student_id`: optional student ID used as password attempt

The service:
1. tries `pikepdf` decryption with the student ID
2. rewrites every page through `PyMuPDF` into a fresh PDF
3. returns the cleaned PDF without storing it

## Local run

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 10000
```

## Render

Create a new Web Service from this repo and use Docker.

Health check path:
- `/health`

The service does not persist uploaded documents after processing.
