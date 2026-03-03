from sqlalchemy.orm import Session

from app.models import Person


def get_all(db: Session) -> list[Person]:
    return db.query(Person).order_by(Person.id).all()


def get_by_id(db: Session, person_id: int) -> Person | None:
    return db.query(Person).filter(Person.id == person_id).first()


def update_name(db: Session, person_id: int, name: str) -> Person | None:
    person = get_by_id(db, person_id)
    if person is None:
        return None
    person.name = name
    db.commit()
    db.refresh(person)
    return person


def seed_persons(db: Session) -> None:
    """Maak 2 standaard personen aan als de tabel leeg is."""
    if db.query(Person).count() == 0:
        db.add(Person(name="Persoon A"))
        db.add(Person(name="Persoon B"))
        db.commit()
