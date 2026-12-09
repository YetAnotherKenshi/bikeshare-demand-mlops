from importlib.resources import files
from pathlib import Path
from uuid import UUID, uuid4

import pika
import psycopg
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .connections import QUEUE, broker, database, queue_channel
from .contracts import Forecast, Job, Scenario, Ticket

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Прогноз спроса", version="1.0", docs_url=None, redoc_url=None,
              description="Почасовой прогноз числа аренд по всей сети Capital Bikeshare.")
app.mount("/assets", StaticFiles(directory=STATIC), name="assets")
app.mount("/swagger", StaticFiles(directory=str(files("swagger_ui") / "static")), name="swagger")


@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(STATIC / "index.html")


@app.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(openapi_url=app.openapi_url, title="Прогноз спроса · API",
                               swagger_js_url="/swagger/swagger-ui-bundle.js",
                               swagger_css_url="/swagger/swagger-ui.css",
                               swagger_favicon_url="data:,",
                               swagger_ui_parameters={"validatorUrl": None})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/forecasts", status_code=202, response_model=Ticket)
def submit(scenario: Scenario, response: Response):
    """Поставить сценарий в очередь. Адрес результата вернётся в заголовке Location."""
    job = Job(id=uuid4(), **scenario.model_dump())
    try:
        with broker() as connection:
            channel = queue_channel(connection)
            channel.confirm_delivery()
            channel.basic_publish(exchange="", routing_key=QUEUE, body=job.model_dump_json(),
                                  properties=pika.BasicProperties(delivery_mode=2), mandatory=True)
    except pika.exceptions.AMQPError as exc:
        raise HTTPException(503, "Очередь временно недоступна") from exc
    response.headers["Location"] = f"/api/forecasts/{job.id}"
    return Ticket(id=job.id)


@app.get("/api/forecasts", response_model=list[Forecast])
def history(weather: int | None = Query(None, ge=1, le=4), limit: int = Query(10, ge=1, le=100)):
    """Последние готовые прогнозы, от новых к старым. Фильтр по погоде опционален."""
    query = "SELECT * FROM forecasts"
    args = []
    if weather is not None:
        query += " WHERE weather = %s"
        args.append(weather)
    query += " ORDER BY created_at DESC, id LIMIT %s"
    try:
        with database() as conn:
            return conn.execute(query, [*args, limit]).fetchall()
    except psycopg.OperationalError as exc:
        raise HTTPException(503, "История временно недоступна") from exc


@app.get("/api/forecasts/{forecast_id}", response_model=Forecast)
def result(forecast_id: UUID):
    """Вернуть готовый прогноз. До записи результата или для неизвестного ID возвращает 404."""
    try:
        with database() as conn:
            row = conn.execute("SELECT * FROM forecasts WHERE id = %s", (forecast_id,)).fetchone()
    except psycopg.OperationalError as exc:
        raise HTTPException(503, "Хранилище временно недоступно") from exc
    if row is None:
        raise HTTPException(404, "Готового прогноза с таким ID пока нет")
    return row
