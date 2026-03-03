from sqlalchemy.orm import Session, joinedload

from app.models import PeriodLine
from app.schemas import PayerUpdate, PeriodLineCreate, PeriodLineUpdate


def get_for_period(db: Session, period_id: int, category_id: int | None = None) -> list[PeriodLine]:
    q = (
        db.query(PeriodLine)
        .options(joinedload(PeriodLine.category), joinedload(PeriodLine.payer))
        .filter(PeriodLine.period_id == period_id)
    )
    if category_id is not None:
        q = q.filter(PeriodLine.category_id == category_id)
    return q.order_by(PeriodLine.id).all()


def get_by_id(db: Session, line_id: int) -> PeriodLine | None:
    return (
        db.query(PeriodLine)
        .options(joinedload(PeriodLine.category), joinedload(PeriodLine.payer))
        .filter(PeriodLine.id == line_id)
        .first()
    )


def create(db: Session, period_id: int, data: PeriodLineCreate) -> PeriodLine:
    line = PeriodLine(
        period_id=period_id,
        template_id=None,
        description=data.description,
        amount=data.amount,
        category_id=data.category_id,
        notes=data.notes,
        split_mode=data.split_mode.value,
        override_share_a=data.override_share_a,
        override_share_b=data.override_share_b,
        payer_person_id=data.payer_person_id,
        paid_status=1 if data.paid_status else 0,
        line_type=data.line_type.value,
    )
    db.add(line)
    db.commit()
    db.refresh(line)
    return get_by_id(db, line.id)


def update(db: Session, line_id: int, data: PeriodLineUpdate) -> PeriodLine | None:
    line = get_by_id(db, line_id)
    if line is None:
        return None
    line.description = data.description
    line.amount = data.amount
    line.category_id = data.category_id
    line.notes = data.notes
    line.split_mode = data.split_mode.value
    line.override_share_a = data.override_share_a
    line.override_share_b = data.override_share_b
    line.payer_person_id = data.payer_person_id
    line.paid_status = 1 if data.paid_status else 0
    line.line_type = data.line_type.value
    db.commit()
    db.refresh(line)
    return get_by_id(db, line_id)


def update_payer(db: Session, line_id: int, data: PayerUpdate) -> PeriodLine | None:
    line = get_by_id(db, line_id)
    if line is None:
        return None
    line.payer_person_id = data.payer_person_id
    line.paid_status = 1 if data.paid_status else 0
    db.commit()
    db.refresh(line)
    return get_by_id(db, line_id)


def duplicate(db: Session, line_id: int) -> PeriodLine:
    src = get_by_id(db, line_id)
    new = PeriodLine(
        period_id=src.period_id,
        template_id=src.template_id,
        description=src.description,
        amount=src.amount,
        category_id=src.category_id,
        notes=src.notes,
        split_mode=src.split_mode,
        override_share_a=src.override_share_a,
        override_share_b=src.override_share_b,
        payer_person_id=src.payer_person_id,
        paid_status=src.paid_status,
        line_type=src.line_type,
    )
    db.add(new)
    db.commit()
    db.refresh(new)
    return get_by_id(db, new.id)


def mark_all_paid(db: Session, period_id: int) -> int:
    result = (
        db.query(PeriodLine)
        .filter(PeriodLine.period_id == period_id, PeriodLine.payer_person_id != None)
        .update({"paid_status": 1})
    )
    db.commit()
    return result


def delete_all(db: Session, period_id: int) -> int:
    count = db.query(PeriodLine).filter(PeriodLine.period_id == period_id).delete()
    db.commit()
    return count


def delete(db: Session, line_id: int) -> bool:
    line = db.query(PeriodLine).filter(PeriodLine.id == line_id).first()
    if line is None:
        return False
    db.delete(line)
    db.commit()
    return True
