import logging

from pydantic import ValidationError

from .connections import QUEUE, broker, database, queue_channel
from .contracts import Job
from .model import load_model, predict_day

log = logging.getLogger("forecast.worker")


def consume():
    model = load_model()
    with broker() as connection:
        channel = queue_channel(connection)
        channel.basic_qos(prefetch_count=1)

        def process(ch, delivery, properties, body):
            try:
                job = Job.model_validate_json(body)
            except ValidationError:
                log.error("invalid_message delivery=%s", delivery.delivery_tag)
                ch.basic_reject(delivery.delivery_tag, requeue=False)
                return
            hourly = predict_day(model, job.scenario_date, job.holiday, job.temp_c, job.weather)
            # If PostgreSQL fails, closing the AMQP connection returns the job to the queue.
            with database() as conn:
                saved = conn.execute(
                    """INSERT INTO forecasts (id, scenario_date, holiday, temp_c, weather, hourly, model_version)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)
                       ON CONFLICT (id) DO NOTHING""",
                    (job.id, job.scenario_date, job.holiday, job.temp_c, job.weather,
                     hourly, model["version"]),
                ).rowcount
            ch.basic_ack(delivery.delivery_tag)
            log.info("forecast_%s id=%s model=%s", "saved" if saved else "duplicate", job.id, model["version"])

        channel.basic_consume(queue=QUEUE, on_message_callback=process)
        log.info("worker_ready queue=%s model=%s", QUEUE, model["version"])
        channel.start_consuming()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("pika").setLevel(logging.WARNING)
    consume()
