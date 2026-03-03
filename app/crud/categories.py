from sqlalchemy.orm import Session

from app.models import Category, PeriodLine, Template


def get_all(db: Session) -> list[Category]:
    return db.query(Category).order_by(Category.name).all()


def get_by_id(db: Session, category_id: int) -> Category | None:
    return db.query(Category).filter(Category.id == category_id).first()


def create(db: Session, name: str) -> Category:
    cat = Category(name=name)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def update(db: Session, category_id: int, name: str) -> Category | None:
    cat = get_by_id(db, category_id)
    if cat is None:
        return None
    cat.name = name
    db.commit()
    db.refresh(cat)
    return cat


def is_in_use(db: Session, category_id: int) -> bool:
    in_templates = db.query(Template).filter(Template.category_id == category_id).count() > 0
    in_lines = db.query(PeriodLine).filter(PeriodLine.category_id == category_id).count() > 0
    return in_templates or in_lines


def delete(db: Session, category_id: int) -> bool:
    cat = get_by_id(db, category_id)
    if cat is None:
        return False
    db.delete(cat)
    db.commit()
    return True
