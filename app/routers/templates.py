from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import TemplateCreate, TemplateOut, TemplateUpdate

router = APIRouter(prefix="/api/templates", tags=["templates"])


def _to_out(t) -> TemplateOut:
    return TemplateOut(
        id=t.id,
        description=t.description,
        amount=t.amount,
        category_id=t.category_id,
        category_name=t.category.name if t.category else "",
        notes=t.notes,
        split_mode=t.split_mode,
        override_share_a=t.override_share_a,
        override_share_b=t.override_share_b,
        active=bool(t.active),
        line_type=t.line_type,
    )


@router.get("", response_model=list[TemplateOut])
def list_templates(db: Session = Depends(get_db)):
    return [_to_out(t) for t in crud.templates.get_all(db)]


@router.post("", response_model=TemplateOut, status_code=201)
def create_template(data: TemplateCreate, db: Session = Depends(get_db)):
    # Controleer of categorie bestaat
    if crud.categories.get_by_id(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Categorie niet gevonden")
    return _to_out(crud.templates.create(db, data))


@router.put("/{template_id}", response_model=TemplateOut)
def update_template(template_id: int, data: TemplateUpdate, db: Session = Depends(get_db)):
    if crud.categories.get_by_id(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Categorie niet gevonden")
    tpl = crud.templates.update(db, template_id, data)
    if tpl is None:
        raise HTTPException(status_code=404, detail="Template niet gevonden")
    return _to_out(tpl)


@router.patch("/{template_id}/toggle", response_model=TemplateOut)
def toggle_template(template_id: int, db: Session = Depends(get_db)):
    tpl = crud.templates.toggle_active(db, template_id)
    if tpl is None:
        raise HTTPException(status_code=404, detail="Template niet gevonden")
    return _to_out(tpl)


@router.delete("/{template_id}", status_code=204)
def delete_template(template_id: int, db: Session = Depends(get_db)):
    if not crud.templates.delete(db, template_id):
        raise HTTPException(status_code=404, detail="Template niet gevonden")
