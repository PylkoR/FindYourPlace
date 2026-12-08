"""ORM models."""

from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Float, ForeignKey, Index, Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class CarPark(Base):
    __tablename__ = "car_parks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    type: Mapped[str] = mapped_column(String(16))  # "pr" | "city"
    address: Mapped[str] = mapped_column(String(256))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    capacity: Mapped[int] = mapped_column(Integer)
    station_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    station_mode: Mapped[str | None] = mapped_column(String(16), nullable=True)
    station_walk_m: Mapped[int | None] = mapped_column(Integer, nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    snapshots: Mapped[list["OccupancySnapshot"]] = relationship(back_populates="car_park")


class OccupancySnapshot(Base):
    __tablename__ = "occupancy_snapshots"
    __table_args__ = (Index("ix_snap_park_time", "car_park_id", "observed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    car_park_id: Mapped[str] = mapped_column(ForeignKey("car_parks.id"))
    observed_at: Mapped[datetime] = mapped_column(DateTime)  # naive local time (Europe/Warsaw)
    free_spaces: Mapped[int] = mapped_column(Integer)
    capacity: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(16))

    car_park: Mapped[CarPark] = relationship(back_populates="snapshots")

    @property
    def occupancy(self) -> float:
        return 1 - self.free_spaces / self.capacity if self.capacity else 1.0


class DemandReport(Base):
    """A driver declaring "I will park here at this time" (slide 6 - user demand)."""

    __tablename__ = "demand_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    car_park_id: Mapped[str] = mapped_column(ForeignKey("car_parks.id"), index=True)
    arrival_date: Mapped[date] = mapped_column(Date)
    arrival_time: Mapped[time] = mapped_column(Time)
    created_at: Mapped[datetime] = mapped_column(DateTime)
