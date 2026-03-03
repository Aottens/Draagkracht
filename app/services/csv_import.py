"""
CSV import service – parse Rabobank CSV en match transacties met perioderegels.
"""
import csv
import io
from datetime import datetime

from app.schemas import CsvTransaction, CsvMatchResult, CsvImportPreview


# ── Rabobank CSV parsing ──────────────────────────────────────────────────────

def parse_rabobank_csv(content: bytes) -> list[CsvTransaction]:
    """
    Parse een Rabobank CSV-bestand (v1.1 formaat).

    Kolommen (0-indexed):
      4  = Datum (YYYY-MM-DD)
      6  = Bedrag (+99,01 of -10,00)
      9  = Naam tegenpartij
      19 = Omschrijving-1
      20 = Omschrijving-2
      21 = Omschrijving-3
    """
    # Probeer UTF-8, fallback naar Latin-1
    try:
        text = content.decode("utf-8-sig")  # utf-8 met optionele BOM
    except UnicodeDecodeError:
        text = content.decode("iso-8859-1")

    reader = csv.reader(io.StringIO(text), delimiter=",", quotechar='"')

    transactions: list[CsvTransaction] = []
    header_skipped = False

    for row in reader:
        # Sla lege rijen en header over
        if not row or len(row) < 22:
            continue

        # Eerste rij met tekst is de header
        if not header_skipped:
            header_skipped = True
            # Controleer of het daadwerkelijk een header is
            if not _is_date(row[4]):
                continue

        # Parse datum
        date_str = row[4].strip()
        if not _is_date(date_str):
            continue

        # Parse bedrag: "+1.234,56" of "-10,00" → float
        amount = _parse_amount(row[6])
        if amount is None:
            continue

        # Naam tegenpartij
        counterparty = row[9].strip()

        # Omschrijving: combineer velden 19, 20, 21
        desc_parts = [row[19].strip(), row[20].strip(), row[21].strip()]
        description = " ".join(p for p in desc_parts if p)

        transactions.append(CsvTransaction(
            date=date_str,
            amount=amount,
            counterparty=counterparty,
            description=description,
        ))

    return transactions


def _is_date(s: str) -> bool:
    """Controleer of string een datum is in YYYY-MM-DD formaat."""
    try:
        datetime.strptime(s.strip(), "%Y-%m-%d")
        return True
    except (ValueError, AttributeError):
        return False


def _parse_amount(raw: str) -> float | None:
    """
    Parse Rabobank bedrag: "+1.234,56" of "-10,00" → float.
    Stap 1: verwijder duizendtal-punten
    Stap 2: vervang decimale komma door punt
    """
    try:
        s = raw.strip().replace('"', '')
        # Verwijder duizendtal-punten (punt vóór de decimale komma)
        s = s.replace(".", "")
        # Decimale komma → punt
        s = s.replace(",", ".")
        return float(s)
    except (ValueError, AttributeError):
        return None


# ── Matching logica ───────────────────────────────────────────────────────────

def match_transactions(
    transactions: list[CsvTransaction],
    period_lines: list,
    period_start: str,
    period_end: str,
    period_id: int,
) -> CsvImportPreview:
    """
    Match CSV-transacties met bestaande perioderegels.

    Retourneert een CsvImportPreview met drie groepen:
    - matched (confidence >= 70): goede matches
    - maybe_matched (30-69): mogelijk matches
    - unmatched (< 30): geen match gevonden
    """
    # Filter transacties op datumbereik van de periode
    start_dt = datetime.fromisoformat(period_start)
    end_dt = datetime.fromisoformat(period_end)

    in_range = []
    skipped = 0

    for t in transactions:
        t_dt = datetime.strptime(t.date, "%Y-%m-%d")
        if start_dt <= t_dt <= end_dt:
            in_range.append(t)
        else:
            skipped += 1

    # Match elke transactie
    matched = []
    maybe_matched = []
    unmatched = []
    used_line_ids: set[int] = set()  # voorkom dubbele matches

    for t in in_range:
        best_match = _find_best_match(t, period_lines, used_line_ids)

        if best_match["confidence"] >= 70:
            matched.append(best_match)
            if best_match["matched_line_id"]:
                used_line_ids.add(best_match["matched_line_id"])
        elif best_match["confidence"] >= 30:
            maybe_matched.append(best_match)
            if best_match["matched_line_id"]:
                used_line_ids.add(best_match["matched_line_id"])
        else:
            unmatched.append(best_match)

    return CsvImportPreview(
        period_id=period_id,
        matched=matched,
        maybe_matched=maybe_matched,
        unmatched=unmatched,
        skipped=skipped,
    )


def _find_best_match(
    transaction: CsvTransaction,
    period_lines: list,
    used_ids: set[int],
) -> dict:
    """
    Zoek de beste match voor een transactie in de perioderegels.
    Match op bedrag (exact) + fuzzy naam.
    """
    t_amount = abs(transaction.amount)
    t_text = f"{transaction.counterparty} {transaction.description}".lower()

    best_confidence = 0.0
    best_line_id = None
    best_line_desc = None

    for line in period_lines:
        if line.id in used_ids:
            continue

        # Exact bedragmatch (afronding op 2 decimalen)
        if abs(line.amount - t_amount) > 0.01:
            continue

        # Bedrag matcht! Basispunten: 50
        confidence = 50.0

        # Fuzzy naam score (0-50 extra punten)
        line_text = line.description.lower()
        name_score = _fuzzy_score(t_text, line_text)
        confidence += name_score * 0.5  # max +50

        if confidence > best_confidence:
            best_confidence = confidence
            best_line_id = line.id
            best_line_desc = line.description

    return CsvMatchResult(
        transaction=transaction,
        matched_line_id=best_line_id,
        matched_line_description=best_line_desc,
        confidence=round(best_confidence, 1),
        match_type="exact" if best_confidence >= 70 else ("fuzzy" if best_confidence >= 30 else "none"),
    ).model_dump()


def _fuzzy_score(transaction_text: str, line_description: str) -> float:
    """
    Eenvoudige fuzzy matching score (0-100).
    Combineert substring match en token overlap.
    """
    if not transaction_text or not line_description:
        return 0.0

    score = 0.0

    # 1. Exacte substring match (40 punten)
    if line_description in transaction_text:
        score += 40.0
    elif transaction_text in line_description:
        score += 35.0

    # 2. Token overlap (60 punten max)
    t_tokens = set(transaction_text.split())
    l_tokens = set(line_description.split())

    # Verwijder korte woorden (< 3 chars) voor betere matching
    t_tokens = {t for t in t_tokens if len(t) >= 3}
    l_tokens = {t for t in l_tokens if len(t) >= 3}

    if t_tokens and l_tokens:
        overlap = t_tokens & l_tokens
        # Score gebaseerd op hoeveel van de regel-tokens gevonden zijn
        if l_tokens:
            token_ratio = len(overlap) / len(l_tokens)
            score += token_ratio * 60.0

    return min(score, 100.0)
