"""Check the running stack. With --benchmark, send 40 scenarios from 4 clients."""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:" + os.environ.get("APP_PORT", "8080")
SCENARIO = {"scenario_date": "2012-10-05", "temp_c": 18, "weather": 1, "holiday": False}


def request(path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(BASE + path, data=body, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        return response.status, json.load(response)


def resolve(scenario):
    status, job = request("/api/forecasts", scenario)
    assert status == 202
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            status, result = request("/api/forecasts/" + job["id"])
        except HTTPError as exc:
            if exc.code != 404:
                raise
            time.sleep(0.05)
            continue
        assert status == 200 and result["id"] == job["id"]
        assert all(result[key] == value for key, value in scenario.items())
        assert len(result["hourly"]) == 24 and all(isinstance(n, int) and n >= 0 for n in result["hourly"])
        assert result["model_version"]
        return result
    raise TimeoutError(job["id"])


def smoke():
    assert request("/health")[1]["status"] == "ok"
    try:
        request("/api/forecasts", {**SCENARIO, "temp_c": 50})
    except HTTPError as exc:
        assert exc.code == 422
    else:
        raise AssertionError("Invalid temperature was accepted")
    first = resolve(SCENARIO)
    wet = resolve({**SCENARIO, "weather": 3})
    assert wet["hourly"] != first["hourly"]
    _, history = request("/api/forecasts?weather=3&limit=100")
    assert all(row["weather"] == 3 for row in history)
    assert any(row["id"] == wet["id"] for row in history)
    print(f"OK · {first['model_version']} · 24 часа · {sum(first['hourly'])} поездок")


def benchmark():
    scenarios = [{**SCENARIO, "scenario_date": f"2012-10-{1+i%28:02d}", "weather": 1+i%3,
                  "temp_c": 10+i%18} for i in range(40)]
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(resolve, scenarios))
    seconds = time.perf_counter() - start
    assert len({row["id"] for row in results}) == len(scenarios)
    print(f"{len(results)} scenarios / {seconds:.3f} s = {len(results)/seconds:.2f} scenarios/s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    smoke()
    if args.benchmark:
        benchmark()
