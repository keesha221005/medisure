"""Rules for data sent to the API."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

UNITS = {
    "hemoglobin": "g/dL",
    "total_cholesterol": "mg/dL",
    "hdl": "mg/dL",
    "ldl": "mg/dL",
    "fasting_glucose": "mg/dL",
    "hba1c": "%",
    "creatinine": "mg/dL",
    "alt": "U/L",
}


class ResultIn(BaseModel):
    test: str
    value: float = Field(ge=0, le=10000, allow_inf_nan=False)
    unit: str
    source: Literal["report", "edited", "manual"]

    @model_validator(mode="after")
    def check_test_and_unit(self):
        if self.test not in UNITS:
            raise ValueError(f"Unknown test: {self.test}")
        if self.unit != UNITS[self.test]:
            raise ValueError(f"{self.test} must be in {UNITS[self.test]}")
        return self


class ConfirmationIn(BaseModel):
    test_date: date
    results: list[ResultIn] = Field(min_length=1)

    @field_validator("test_date")
    @classmethod
    def not_in_future(cls, value):
        if value > date.today():
            raise ValueError("Test date cannot be in the future")
        return value

    @field_validator("results")
    @classmethod
    def no_duplicates(cls, results):
        if len({r.test for r in results}) != len(results):
            raise ValueError("Each test can appear only once")
        return results