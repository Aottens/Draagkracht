from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app import crud
from app.database import get_db
from app.models import PeriodLine
from app.schemas import BalanceOut
from app.services.balance import calculate_balance

router = APIRouter(prefix="/api/periods", tags=["balance"])


@router.get("/{period_id}/balance", response_model=BalanceOut)
def get_balance(period_id: int, db: Session = Depends(get_db)):
    period = crud.periods.get_by_id(db, period_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")

    persons = crud.persons.get_all(db)
    if len(persons) < 2:
        raise HTTPException(status_code=500, detail="Personen niet geconfigureerd")

    person_a = persons[0]
    person_b = persons[1]

    # Haal regels op met alle relaties
    lines = (
        db.query(PeriodLine)
        .options(
            joinedload(PeriodLine.category),
            joinedload(PeriodLine.payer),
        )
        .filter(PeriodLine.period_id == period_id)
        .order_by(PeriodLine.id)
        .all()
    )

    result = calculate_balance(period, lines, person_a.id, person_a.name, person_b.name)
    return BalanceOut(**result)
