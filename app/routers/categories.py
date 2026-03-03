from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import CategoryCreate, CategoryOut, CategoryUpdate

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return crud.categories.get_all(db)


@router.post("", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    return crud.categories.create(db, data.name)


@router.put("/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, data: CategoryUpdate, db: Session = Depends(get_db)):
    cat = crud.categories.update(db, category_id, data.name)
    if cat is None:
        raise HTTPException(status_code=404, detail="Categorie niet gevonden")
    return cat


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    if crud.categories.is_in_use(db, category_id):
        raise HTTPException(
            status_code=409,
            detail="Categorie kan niet verwijderd worden: deze wordt nog gebruikt door templates of perioderegels.",
        )
    if not crud.categories.delete(db, category_id):
        raise HTTPException(status_code=404, detail="Categorie niet gevonden")
