"""
Periode datumlogica: 25e t/m 24e van de volgende maand.
"""
from datetime import datetime


def get_period_start(year: int, month: int) -> datetime:
    return datetime(year, month, 25, 0, 0, 0)


def get_period_end(start: datetime) -> datetime:
    """Geeft het einde van de periode: 24e van de maand ná de startmaand."""
    if start.month == 12:
        next_year, next_month = start.year + 1, 1
    else:
        next_year, next_month = start.year, start.month + 1
    return datetime(next_year, next_month, 24, 23, 59, 59)


def get_current_period_start() -> datetime:
    """Bepaalt de startdatum van de huidige periode op basis van vandaag."""
    now = datetime.now()
    if now.day >= 25:
        return get_period_start(now.year, now.month)
    # Vorige maand
    if now.month == 1:
        return get_period_start(now.year - 1, 12)
    return get_period_start(now.year, now.month - 1)


def get_prev_period_start(start: datetime) -> datetime:
    if start.month == 1:
        return get_period_start(start.year - 1, 12)
    return get_period_start(start.year, start.month - 1)


def get_next_period_start(start: datetime) -> datetime:
    if start.month == 12:
        return get_period_start(start.year + 1, 1)
    return get_period_start(start.year, start.month + 1)


def period_start_to_iso(start: datetime) -> str:
    return start.strftime("%Y-%m-%dT%H:%M:%S")


def period_end_to_iso(end: datetime) -> str:
    return end.strftime("%Y-%m-%dT%H:%M:%S")


def calculate_shares(salary_a: float, salary_b: float) -> tuple[float, float]:
    """Berekent draagkrachtpercentages (afronden op 2 decimalen)."""
    total = salary_a + salary_b
    share_a = round(salary_a / total * 100, 2)
    share_b = round(100 - share_a, 2)
    return share_a, share_b
