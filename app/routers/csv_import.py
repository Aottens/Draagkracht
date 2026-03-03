"""
CSV import router – upload bankafschrift, preview matches, bevestig import.
"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.models import PeriodLine
from app.schemas import CsvConfirmImport, CsvImportPreview
from app.services.csv_import import match_transactions, parse_rabobank_csv

router = APIRouter(prefix="/api/periods", tags=["csv-import"])


@router.post("/{period_id}/import-csv/preview", response_model=CsvImportPreview)
async def preview_csv_import(
    period_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload CSV en preview matches (slaat niets op)."""
    period = crud.periods.get_by_id(db, period_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")

    # Lees en parse CSV
    try:
        content = await file.read()
        transactions = parse_rabobank_csv(content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Fout bij lezen CSV: {e}")

    if not transactions:
        raise HTTPException(status_code=400, detail="Geen transacties gevonden in het CSV-bestand")

    # Haal bestaande regels op
    lines = crud.period_lines.get_for_period(db, period_id)

    # Match transacties met regels
    preview = match_transactions(
        transactions=transactions,
        period_lines=lines,
        period_start=period.start_datetime,
        period_end=period.end_datetime,
        period_id=period_id,
    )

    return preview


@router.post("/{period_id}/import-csv/confirm", status_code=200)
def confirm_csv_import(
    period_id: int,
    data: CsvConfirmImport,
    db: Session = Depends(get_db),
):
    """Bevestig import: markeer matches als betaald + voeg nieuwe regels toe."""
    period = crud.periods.get_by_id(db, period_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Periode niet gevonden")

    updated = 0
    added = 0

    # 1. Markeer gematchte regels als betaald
    for match in data.matches_to_apply:
        if match.mark_paid:
            line = db.query(PeriodLine).filter(PeriodLine.id == match.line_id).first()
            if line and line.period_id == period_id:
                line.paid_status = 1
                updated += 1

    # 2. Voeg nieuwe regels toe (niet-gematchte transacties)
    # Zoek of maak een "Overig" categorie voor nieuwe regels
    default_cat = _get_or_create_default_category(db)

    for t in data.new_lines:
        # Negatief = kosten (expense), positief = inkomsten (income)
        line_type = "income" if t.amount > 0 else "expense"
        new_line = PeriodLine(
            period_id=period_id,
            template_id=None,
            description=t.counterparty or t.description or "CSV import",
            amount=abs(t.amount),
            category_id=default_cat.id,
            notes=f"CSV import {t.date}: {t.description}",
            split_mode="draagkracht",
            override_share_a=None,
            override_share_b=None,
            payer_person_id=None,
            paid_status=1,  # uit bankafschrift = betaald
            line_type=line_type,
        )
        db.add(new_line)
        added += 1

    db.commit()

    return {
        "updated": updated,
        "added": added,
        "message": f"{updated} regels als betaald gemarkeerd, {added} nieuwe regels toegevoegd.",
    }


def _get_or_create_default_category(db: Session):
    """Zoek categorie 'Overig', maak aan als die niet bestaat."""
    cats = crud.categories.get_all(db)
    for cat in cats:
        if cat.name.lower() == "overig":
            return cat
    # Maak aan
    return crud.categories.create(db, "Overig")
