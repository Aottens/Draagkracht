from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import PayerUpdate, PeriodLineCreate, PeriodLineOut, PeriodLineUpdate

router = APIRouter(prefix="/api/periods", tags=["period_lines"])


def _to_out(line) -> PeriodLineOut:
    return PeriodLineOut(
        id=line.id,
        period_id=line.period_id,
        template_id=line.template_id,
        description=line.description,
        amount=line.amount,
        category_id=line.category_id,
        category_name=line.category.name if line.category else "",
        notes=line.notes,
        split_mode=line.split_mode,
        override_share_a=line.override_share_a,
        override_share_b=line.override_share_b,
        payer_person_id=line.payer_person_id,
        payer_name=line.payer.name if line.payer else None,
        paid_status=bool(line.paid_status),
        line_type=line.line_type,
    )


@router.get("/{period_id}/lines", response_model=list[PeriodLineOut])
def list_lines(period_id: int, category_id: int | None = None, db: Session = Depends(get_db)):
    return [_to_out(l) for l in crud.period_lines.get_for_period(db, period_id, category_id)]


@router.post("/{period_id}/lines", response_model=PeriodLineOut, status_code=201)
def create_line(period_id: int, data: PeriodLineCreate, db: Session = Depends(get_db)):
    if crud.periods.get_by_id(db, period_id) is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")
    if crud.categories.get_by_id(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Categorie niet gevonden")
    return _to_out(crud.period_lines.create(db, period_id, data))


@router.delete("/{period_id}/lines/clear-all", status_code=200)
def clear_all_lines(period_id: int, db: Session = Depends(get_db)):
    if crud.periods.get_by_id(db, period_id) is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")
    count = crud.period_lines.delete_all(db, period_id)
    return {"deleted": count}


@router.post("/{period_id}/lines/mark-all-paid", status_code=200)
def mark_all_paid(period_id: int, db: Session = Depends(get_db)):
    if crud.periods.get_by_id(db, period_id) is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")
    count = crud.period_lines.mark_all_paid(db, period_id)
    return {"updated": count}


@router.post("/{period_id}/lines/{line_id}/duplicate", response_model=PeriodLineOut, status_code=201)
def duplicate_line(period_id: int, line_id: int, db: Session = Depends(get_db)):
    line = crud.period_lines.get_by_id(db, line_id)
    if line is None or line.period_id != period_id:
        raise HTTPException(status_code=404, detail="Perioderegel niet gevonden")
    return _to_out(crud.period_lines.duplicate(db, line_id))


@router.put("/{period_id}/lines/{line_id}", response_model=PeriodLineOut)
def update_line(period_id: int, line_id: int, data: PeriodLineUpdate, db: Session = Depends(get_db)):
    line = crud.period_lines.get_by_id(db, line_id)
    if line is None or line.period_id != period_id:
        raise HTTPException(status_code=404, detail="Perioderegel niet gevonden")
    if crud.categories.get_by_id(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Categorie niet gevonden")
    return _to_out(crud.period_lines.update(db, line_id, data))


@router.patch("/{period_id}/lines/{line_id}/payer", response_model=PeriodLineOut)
def update_payer(period_id: int, line_id: int, data: PayerUpdate, db: Session = Depends(get_db)):
    line = crud.period_lines.get_by_id(db, line_id)
    if line is None or line.period_id != period_id:
        raise HTTPException(status_code=404, detail="Perioderegel niet gevonden")
    return _to_out(crud.period_lines.update_payer(db, line_id, data))


@router.delete("/{period_id}/lines/{line_id}", status_code=204)
def delete_line(period_id: int, line_id: int, db: Session = Depends(get_db)):
    line = crud.period_lines.get_by_id(db, line_id)
    if line is None or line.period_id != period_id:
        raise HTTPException(status_code=404, detail="Perioderegel niet gevonden")
    crud.period_lines.delete(db, line_id)
