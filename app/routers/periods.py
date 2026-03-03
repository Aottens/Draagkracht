from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import PeriodCreate, PeriodOut, PeriodSalaryUpdate
from app.services.period_logic import (
    get_current_period_start,
    get_next_period_start,
    get_prev_period_start,
    period_start_to_iso,
)

router = APIRouter(prefix="/api/periods", tags=["periods"])


@router.get("", response_model=list[PeriodOut])
def list_periods(db: Session = Depends(get_db)):
    return crud.periods.get_all(db)


@router.get("/current")
def get_current_period(db: Session = Depends(get_db)):
    period = crud.periods.get_current(db)
    if period is None:
        return {"exists": False, "start_iso": period_start_to_iso(get_current_period_start())}
    return {"exists": True, "period_id": period.id}


@router.post("", response_model=PeriodOut, status_code=201)
def create_period(data: PeriodCreate, db: Session = Depends(get_db)):
    # Controleer of periode voor deze startdatum al bestaat
    start = get_current_period_start()
    start_iso = period_start_to_iso(start)
    existing = crud.periods.get_by_start(db, start_iso)
    if existing:
        raise HTTPException(status_code=409, detail="Er bestaat al een periode met deze startdatum.")
    return crud.periods.create(db, data)


@router.post("/for-start", response_model=PeriodOut, status_code=201)
def create_period_for_start(start_iso: str, salary_a: float, salary_b: float, db: Session = Depends(get_db)):
    """Maak periode aan voor een specifieke startdatum (navigatie naar andere maanden)."""
    existing = crud.periods.get_by_start(db, start_iso)
    if existing:
        raise HTTPException(status_code=409, detail="Er bestaat al een periode met deze startdatum.")
    if salary_a <= 0 or salary_b <= 0:
        raise HTTPException(status_code=422, detail="Salarissen moeten positief zijn.")
    return crud.periods.create_for_start(db, start_iso, salary_a, salary_b)


@router.get("/navigate")
def navigate_period(direction: str, from_id: int, db: Session = Depends(get_db)):
    """Geeft de startdatum van vorige of volgende periode, plus id als die bestaat."""
    period = crud.periods.get_by_id(db, from_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")

    from datetime import datetime
    current_start = datetime.strptime(period.start_datetime, "%Y-%m-%dT%H:%M:%S")

    if direction == "prev":
        target_start = get_prev_period_start(current_start)
    elif direction == "next":
        target_start = get_next_period_start(current_start)
    else:
        raise HTTPException(status_code=422, detail="direction moet 'prev' of 'next' zijn")

    target_iso = period_start_to_iso(target_start)
    existing = crud.periods.get_by_start(db, target_iso)

    return {
        "start_iso": target_iso,
        "exists": existing is not None,
        "period_id": existing.id if existing else None,
    }


@router.get("/{period_id}", response_model=PeriodOut)
def get_period(period_id: int, db: Session = Depends(get_db)):
    period = crud.periods.get_by_id(db, period_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")
    return period


@router.put("/{period_id}/salaries", response_model=PeriodOut)
def update_salaries(period_id: int, data: PeriodSalaryUpdate, db: Session = Depends(get_db)):
    period = crud.periods.update_salaries(db, period_id, data.salary_a, data.salary_b)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")
    return period


@router.post("/{period_id}/copy-to-next", status_code=200)
def copy_to_next(
    period_id: int,
    salary_a: float | None = None,
    salary_b: float | None = None,
    db: Session = Depends(get_db),
):
    """Kopieert alle regels van de huidige periode naar de volgende.
    Als de volgende periode nog niet bestaat, wordt die aangemaakt met de opgegeven salarissen.
    Als de salarissen niet zijn opgegeven, worden de salarissen van de bronperiode hergebruikt.
    """
    from datetime import datetime
    src = crud.periods.get_by_id(db, period_id)
    if src is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")

    current_start = datetime.strptime(src.start_datetime, "%Y-%m-%dT%H:%M:%S")
    next_start = get_next_period_start(current_start)
    next_iso = period_start_to_iso(next_start)

    dst = crud.periods.get_by_start(db, next_iso)
    created = False
    if dst is None:
        sal_a = salary_a if salary_a is not None else src.salary_a
        sal_b = salary_b if salary_b is not None else src.salary_b
        dst = crud.periods.create_for_start(db, next_iso, sal_a, sal_b)
        created = True

    count = crud.periods.copy_lines_to_period(db, period_id, dst.id)
    return {"period_id": dst.id, "created": created, "copied": count}


@router.post("/{period_id}/generate", status_code=200)
def generate_lines(period_id: int, db: Session = Depends(get_db)):
    """Kopieert actieve templates naar perioderegels."""
    period = crud.periods.get_by_id(db, period_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")
    count = crud.periods.generate_lines_from_templates(db, period)
    return {"generated": count}
