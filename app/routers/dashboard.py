"""
Dashboard API – aggregate data over meerdere periodes voor grafieken en trends.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app import crud
from app.database import get_db
from app.models import Period, PeriodLine
from app.schemas import DashboardOut
from app.services.balance import calculate_balance

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(
    from_period_id: int | None = Query(None),
    to_period_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    """Geaggregeerd overzicht voor het dashboard met grafieken."""
    persons = crud.persons.get_all(db)
    if len(persons) < 2:
        return DashboardOut(
            person_a_name="A",
            person_b_name="B",
            periods=[],
            category_breakdown=[],
            grand_total_expenses=0,
            grand_total_income=0,
            avg_monthly_expenses=0,
        )

    person_a, person_b = persons[0], persons[1]

    # Haal alle periodes op, chronologisch gesorteerd
    all_periods = db.query(Period).order_by(Period.start_datetime.asc()).all()

    # Filter op bereik indien opgegeven
    if from_period_id is not None:
        all_periods = [p for p in all_periods if p.id >= from_period_id]
    if to_period_id is not None:
        all_periods = [p for p in all_periods if p.id <= to_period_id]

    period_summaries = []
    category_totals: dict[str, dict] = {}  # {naam: {amount, count}}
    grand_expenses = 0.0
    grand_income = 0.0

    for period in all_periods:
        # Haal regels op met relaties (zelfde patroon als balance router)
        lines = (
            db.query(PeriodLine)
            .options(
                joinedload(PeriodLine.category),
                joinedload(PeriodLine.payer),
            )
            .filter(PeriodLine.period_id == period.id)
            .order_by(PeriodLine.id)
            .all()
        )

        balance = calculate_balance(
            period, lines, person_a.id, person_a.name, person_b.name
        )

        # Totale inkomsten = salarissen + extra inkomsten (line_type='income')
        period_total_income = period.salary_a + period.salary_b + balance["total_extra_income"]

        period_summaries.append({
            "period_id": period.id,
            "label": "",  # wordt client-side geformateerd
            "start_datetime": period.start_datetime,
            "total_expenses": balance["total_expenses"],
            "total_income": period_total_income,
            "net_balance": balance["net_balance"],
            "net_direction": balance["net_direction"],
        })

        grand_expenses += balance["total_expenses"]
        grand_income += period_total_income

        # Categorie-verdeling (alleen kosten)
        for line in lines:
            if line.line_type == "expense" and line.category:
                cat_name = line.category.name
                if cat_name not in category_totals:
                    category_totals[cat_name] = {"total_amount": 0.0, "line_count": 0}
                category_totals[cat_name]["total_amount"] += line.amount
                category_totals[cat_name]["line_count"] += 1

    num_periods = len(all_periods) or 1
    category_breakdown = [
        {"category_name": name, **vals}
        for name, vals in sorted(
            category_totals.items(), key=lambda x: -x[1]["total_amount"]
        )
    ]

    return DashboardOut(
        person_a_name=person_a.name,
        person_b_name=person_b.name,
        periods=period_summaries,
        category_breakdown=category_breakdown,
        grand_total_expenses=round(grand_expenses, 2),
        grand_total_income=round(grand_income, 2),
        avg_monthly_expenses=round(grand_expenses / num_periods, 2),
    )
