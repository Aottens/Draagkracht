import json
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import BackupData
from app.services import backup as backup_service
from config import DATABASE_URL

router = APIRouter(prefix="/api/backup", tags=["backup"])


@router.get("/export")
def export_backup(db: Session = Depends(get_db)):
    data = backup_service.export_data(db)
    json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    filename = f"draagkracht_backup.json"
    return StreamingResponse(
        BytesIO(json_bytes),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/import", status_code=200)
async def import_backup(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        content = await file.read()
        data = json.loads(content.decode("utf-8"))
        backup = BackupData(**data)
    except (json.JSONDecodeError, ValueError, Exception) as e:
        raise HTTPException(status_code=400, detail=f"Ongeldig backup bestand: {e}")

    db_path = DATABASE_URL.replace("sqlite:///", "")
    try:
        backup_service.import_data(backup, db_path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Sluit de SQLAlchemy sessie en maak hem opnieuw klaar
    db.close()

    return {"message": "Import succesvol. Alle data hersteld."}
