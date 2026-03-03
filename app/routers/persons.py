from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import PersonOut, PersonUpdate

router = APIRouter(prefix="/api/persons", tags=["persons"])


@router.get("", response_model=list[PersonOut])
def list_persons(db: Session = Depends(get_db)):
    return crud.persons.get_all(db)


@router.put("/{person_id}", response_model=PersonOut)
def update_person(person_id: int, data: PersonUpdate, db: Session = Depends(get_db)):
    person = crud.persons.update_name(db, person_id, data.name)
    if person is None:
        raise HTTPException(status_code=404, detail="Persoon niet gevonden")
    return person
