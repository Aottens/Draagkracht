from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class Person(Base):
    __tablename__ = "person"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)

    period_lines = relationship("PeriodLine", back_populates="payer", foreign_keys="PeriodLine.payer_person_id")


class Category(Base):
    __tablename__ = "category"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)

    templates = relationship("Template", back_populates="category")
    period_lines = relationship("PeriodLine", back_populates="category")


class Period(Base):
    __tablename__ = "period"

    id = Column(Integer, primary_key=True, autoincrement=True)
    start_datetime = Column(String, nullable=False)
    end_datetime = Column(String, nullable=False)
    salary_a = Column(Float, nullable=False)
    salary_b = Column(Float, nullable=False)
    share_a = Column(Float, nullable=False)
    share_b = Column(Float, nullable=False)

    lines = relationship("PeriodLine", back_populates="period", cascade="all, delete-orphan")


class Template(Base):
    __tablename__ = "template"

    id = Column(Integer, primary_key=True, autoincrement=True)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    category_id = Column(Integer, ForeignKey("category.id"), nullable=False)
    notes = Column(String, nullable=True)
    split_mode = Column(String, nullable=False, default="draagkracht")
    override_share_a = Column(Float, nullable=True)
    override_share_b = Column(Float, nullable=True)
    active = Column(Integer, nullable=False, default=1)
    line_type = Column(String, nullable=False, default="expense")

    category = relationship("Category", back_populates="templates")
    period_lines = relationship("PeriodLine", back_populates="source_template")


class PeriodLine(Base):
    __tablename__ = "period_line"

    id = Column(Integer, primary_key=True, autoincrement=True)
    period_id = Column(Integer, ForeignKey("period.id"), nullable=False)
    template_id = Column(Integer, ForeignKey("template.id"), nullable=True)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    category_id = Column(Integer, ForeignKey("category.id"), nullable=False)
    notes = Column(String, nullable=True)
    split_mode = Column(String, nullable=False, default="draagkracht")
    override_share_a = Column(Float, nullable=True)
    override_share_b = Column(Float, nullable=True)
    payer_person_id = Column(Integer, ForeignKey("person.id"), nullable=True)
    paid_status = Column(Integer, nullable=False, default=0)
    line_type = Column(String, nullable=False, default="expense")

    period = relationship("Period", back_populates="lines")
    category = relationship("Category", back_populates="period_lines")
    payer = relationship("Person", back_populates="period_lines", foreign_keys=[payer_person_id])
    source_template = relationship("Template", back_populates="period_lines")
