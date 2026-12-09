"""Predict hourly rental demand across the Capital Bikeshare network."""
import json
import math
from datetime import date
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[1] / "model" / "ridge.json"


def features(day: date, hour: int, holiday: bool, temp_c: float, weather: int):
    working = day.weekday() < 5 and not holiday
    slot = 24 * int(working) + hour
    temp = (temp_c - 15) / 15
    angle = 2 * math.pi * (day.timetuple().tm_yday - 1) / 365.25
    # Sparse encoding keeps inference independent of NumPy and BLAS.
    return {
        "intercept": 1.0,
        f"slot_{slot}": 1.0,
        f"temp_{slot}": temp,
        f"temp_sq_{slot}": temp * temp,
        f"summer_{slot}": math.cos(angle),
        f"spring_{slot}": math.sin(angle),
        f"weather_{weather}": 1.0,
        f"weather_{weather}_slot_{slot}": 1.0,
        f"weekday_{day.weekday()}": 1.0,
    }


def predict_hour(coefficients, encoded):
    estimate = sum(coefficients.get(key, 0.0) * value for key, value in encoded.items())
    return round(max(0.0, estimate) ** 2)


def load_model():
    return json.loads(MODEL_PATH.read_text())


def predict_day(model, day, holiday, temp_c, weather):
    return [predict_hour(model["coefficients"], features(day, hour, holiday, temp_c, weather))
            for hour in range(24)]
