from sqlalchemy.orm import Session, joinedload

from app.models import Period, PeriodLine, Template
from app.schemas import PeriodCreate
from app.services.period_logic import (
    calculate_shares,
    get_current_period_start,
    get_period_end,
    period_end_to_iso,
    period_start_to_iso,
)


def get_all(db: Session) -> list[Period]:
    return db.query(Period).order_by(Period.start_datetime.desc()).all()


def get_by_id(db: Session, period_id: int) -> Period | None:
    return (
        db.query(Period)
        .options(
            joinedload(Period.lines).joinedload(PeriodLine.category),
            joinedload(Period.lines).joinedload(PeriodLine.payer),
        )
        .filter(Period.id == period_id)
        .first()
    )


def get_current(db: Session) -> Period | None:
    start = get_current_period_start()
    start_iso = period_start_to_iso(start)
    return db.query(Period).filter(Period.start_datetime == start_iso).first()


def create(db: Session, data: PeriodCreate) -> Period:
    start = get_current_period_start()
    end = get_period_end(start)
    share_a, share_b = calculate_shares(data.salary_a, data.salary_b)
    period = Period(
        start_datetime=period_start_to_iso(start),
        end_datetime=period_end_to_iso(end),
        salary_a=data.salary_a,
        salary_b=data.salary_b,
        share_a=share_a,
        share_b=share_b,
    )
    db.add(period)
    db.commit()
    db.refresh(period)
    return period


def create_for_start(db: Session, start_iso: str, salary_a: float, salary_b: float) -> Period:
    from datetime import datetime
    start = datetime.strptime(start_iso, "%Y-%m-%dT%H:%M:%S")
    end = get_period_end(start)
    share_a, share_b = calculate_shares(salary_a, salary_b)
    period = Period(
        start_datetime=start_iso,
        end_datetime=period_end_to_iso(end),
        salary_a=salary_a,
        salary_b=salary_b,
        share_a=share_a,
        share_b=share_b,
    )
    db.add(period)
    db.commit()
    db.refresh(period)
    return period


def update_salaries(db: Session, period_id: int, salary_a: float, salary_b: float) -> Period | None:
    period = db.query(Period).filter(Period.id == period_id).first()
    if period is None:
        return None
    share_a, share_b = calculate_shares(salary_a, salary_b)
    period.salary_a = salary_a
    period.salary_b = salary_b
    period.share_a = share_a
    period.share_b = share_b
    db.commit()
    db.refresh(period)
    return period


def generate_lines_from_templates(db: Session, period: Period) -> int:
    """Kopieert alle actieve templates naar perioderegels. Geeft aantal toegevoegde regels terug."""
    templates = db.query(Template).filter(Template.active == 1).order_by(Template.id).all()
    count = 0
    for tpl in templates:
        line = PeriodLine(
            period_id=period.id,
            template_id=tpl.id,
            description=tpl.description,
            amount=tpl.amount,
            category_id=tpl.category_id,
            notes=tpl.notes,
            split_mode=tpl.split_mode,
            override_share_a=tpl.override_share_a,
            override_share_b=tpl.override_share_b,
            payer_person_id=None,
            paid_status=0,
            line_type=tpl.line_type,
        )
        db.add(line)
        count += 1
    db.commit()
    return count


def get_by_start(db: Session, start_iso: str) -> Period | None:
    return db.query(Period).filter(Period.start_datetime == start_iso).first()


def copy_lines_to_period(db: Session, src_period_id: int, dst_period_id: int) -> int:
    """Kopieert alle regels van bronperiode naar doelperiode. Geeft aantal gekopieerde regels terug."""
    src_lines = db.query(PeriodLine).filter(PeriodLine.period_id == src_period_id).all()
    count = 0
    for src in src_lines:
        new = PeriodLine(
            period_id=dst_period_id,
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
        count += 1
    db.commit()
    return count
