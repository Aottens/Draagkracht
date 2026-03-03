from sqlalchemy.orm import Session, joinedload

from app.models import Template
from app.schemas import TemplateCreate, TemplateUpdate


def get_all(db: Session) -> list[Template]:
    return (
        db.query(Template)
        .options(joinedload(Template.category))
        .order_by(Template.id)
        .all()
    )


def get_by_id(db: Session, template_id: int) -> Template | None:
    return (
        db.query(Template)
        .options(joinedload(Template.category))
        .filter(Template.id == template_id)
        .first()
    )


def get_active(db: Session) -> list[Template]:
    return (
        db.query(Template)
        .options(joinedload(Template.category))
        .filter(Template.active == 1)
        .order_by(Template.id)
        .all()
    )


def create(db: Session, data: TemplateCreate) -> Template:
    tpl = Template(
        description=data.description,
        amount=data.amount,
        category_id=data.category_id,
        notes=data.notes,
        split_mode=data.split_mode.value,
        override_share_a=data.override_share_a,
        override_share_b=data.override_share_b,
        active=1 if data.active else 0,
        line_type=data.line_type.value,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return get_by_id(db, tpl.id)


def update(db: Session, template_id: int, data: TemplateUpdate) -> Template | None:
    tpl = get_by_id(db, template_id)
    if tpl is None:
        return None
    tpl.description = data.description
    tpl.amount = data.amount
    tpl.category_id = data.category_id
    tpl.notes = data.notes
    tpl.split_mode = data.split_mode.value
    tpl.override_share_a = data.override_share_a
    tpl.override_share_b = data.override_share_b
    tpl.active = 1 if data.active else 0
    tpl.line_type = data.line_type.value
    db.commit()
    db.refresh(tpl)
    return get_by_id(db, tpl.id)


def toggle_active(db: Session, template_id: int) -> Template | None:
    tpl = get_by_id(db, template_id)
    if tpl is None:
        return None
    tpl.active = 0 if tpl.active else 1
    db.commit()
    db.refresh(tpl)
    return get_by_id(db, tpl.id)


def delete(db: Session, template_id: int) -> bool:
    tpl = get_by_id(db, template_id)
    if tpl is None:
        return False
    db.delete(tpl)
    db.commit()
    return True
