"""
Berekening van aandelen per regel en netto saldo per periode.
Gebruikt Decimal om float-afrondingsfouten te vermijden.
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from app.models import Period, PeriodLine


def compute_shares(
    amount: float,
    split_mode: str,
    period_share_a: float,
    override_share_a: Optional[float] = None,
) -> tuple[float, float]:
    """
    Geeft (share_a, share_b) voor één regel.
    Garantie: share_a + share_b == amount (op 2 decimalen exact).
    """
    amt = Decimal(str(amount)).quantize(Decimal("0.01"))

    if split_mode == "override" and override_share_a is not None:
        pct_a = Decimal(str(override_share_a))
    else:
        pct_a = Decimal(str(period_share_a))

    raw_a = amt * pct_a / Decimal("100")
    share_a = raw_a.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    share_b = amt - share_a

    return float(share_a), float(share_b)


def calculate_balance(period: Period, lines: list[PeriodLine], person_a_id: int, person_a_name: str, person_b_name: str) -> dict:
    """
    Berekent wie aan wie hoeveel verschuldigd is.

    Logica per regel:
    - Als A betaalt: B is verschuldigd aan A: (amount - share_a)
    - Als B betaalt: A is verschuldigd aan B: (amount - share_b)
    Positief net = B betaalt A; negatief = A betaalt B.
    """
    net = Decimal("0.00")
    line_details = []
    lines_without_payer = 0

    for line in lines:
        share_a, share_b = compute_shares(
            line.amount,
            line.split_mode,
            period.share_a,
            line.override_share_a,
        )

        payer_name: Optional[str] = None
        if line.payer is not None:
            payer_name = line.payer.name

        if line.payer_person_id is None:
            lines_without_payer += 1
            balance_effect = Decimal("0.00")
        elif line.line_type == "income":
            # Inkomsten: wie ontvangt heeft te veel, moet delen
            if line.payer_person_id == person_a_id:
                # A ontving het geheel, B krijgt share_b
                balance_effect = -(Decimal(str(line.amount)) - Decimal(str(share_a)))
            else:
                # B ontving het geheel, A krijgt share_a
                balance_effect = Decimal(str(line.amount)) - Decimal(str(share_b))
            net += balance_effect
        elif line.payer_person_id == person_a_id:
            # A betaalde het geheel, A had alleen share_a moeten betalen
            balance_effect = Decimal(str(line.amount)) - Decimal(str(share_a))
            net += balance_effect
        else:
            # B betaalde het geheel, B had alleen share_b moeten betalen
            balance_effect = -(Decimal(str(line.amount)) - Decimal(str(share_b)))
            net += balance_effect

        line_details.append(
            {
                "id": line.id,
                "description": line.description,
                "amount": float(line.amount),
                "category_name": line.category.name if line.category else "",
                "split_mode": line.split_mode,
                "payer_id": line.payer_person_id,
                "payer_name": payer_name,
                "computed_share_a": share_a,
                "computed_share_b": share_b,
                "balance_effect": float(balance_effect.quantize(Decimal("0.01"))),
                "line_type": line.line_type,
            }
        )

    net_rounded = float(net.quantize(Decimal("0.01")))

    if net_rounded > 0:
        direction = f"{person_b_name} betaalt {person_a_name}"
    elif net_rounded < 0:
        direction = f"{person_a_name} betaalt {person_b_name}"
    else:
        direction = "Verrekend"

    # Netto over berekening
    total_income = float(Decimal(str(period.salary_a)) + Decimal(str(period.salary_b)))
    total_expenses = float(sum(Decimal(str(l.amount)) for l in lines if l.line_type == "expense"))
    total_extra_income = float(sum(Decimal(str(l.amount)) for l in lines if l.line_type == "income"))
    net_remaining = float(Decimal(str(total_income)) - Decimal(str(total_expenses)) + Decimal(str(total_extra_income)))

    return {
        "period_id": period.id,
        "period_start": period.start_datetime,
        "period_end": period.end_datetime,
        "person_a_name": person_a_name,
        "person_b_name": person_b_name,
        "share_a_pct": period.share_a,
        "share_b_pct": period.share_b,
        "lines": line_details,
        "net_balance": abs(net_rounded),
        "net_direction": direction,
        "lines_without_payer": lines_without_payer,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "total_extra_income": total_extra_income,
        "net_remaining": net_remaining,
    }
