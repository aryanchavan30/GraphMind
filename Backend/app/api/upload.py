import os
import uuid
from fastapi import APIRouter, UploadFile, File, Depends
from app.db.models import User
from app.auth.dependencies import get_current_user

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/api/upload")
async def upload_file(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Upload a document file (PDF, CSV, TXT) for use with Document Loader nodes."""
    file_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename or "file")[1]
    safe_name = f"{file_id}{ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_name)

    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    return {
        "file_id": file_id,
        "filename": file.filename,
        "path": file_path,
    }
