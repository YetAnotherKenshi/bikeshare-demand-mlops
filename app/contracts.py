from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_date: date = Field(description="Местная дата в Вашингтоне", examples=["2012-10-05"])
    holiday: bool = Field(default=False, description="Официальный праздник в этот день")
    temp_c: float = Field(ge=-8, le=39, description="Температура сценария, °C")
    weather: int = Field(ge=1, le=4, description="1 — ясно, 2 — дымка, 3 — осадки, 4 — непогода")


class Job(Scenario):
    id: UUID


class Ticket(BaseModel):
    id: UUID


class Forecast(Job):
    hourly: list[int] = Field(min_length=24, max_length=24, description="Аренды за каждый час, 00–23")
    created_at: datetime
    model_version: str
