import os

import pika
import psycopg
from psycopg.rows import dict_row

QUEUE = "demand.forecasts"


def database():
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=4, row_factory=dict_row)


def broker():
    params = pika.URLParameters(os.environ["AMQP_URL"])
    params.socket_timeout = 4
    params.stack_timeout = 8
    params.blocked_connection_timeout = 5
    return pika.BlockingConnection(params)


def queue_channel(connection):
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE, durable=True)
    return channel
