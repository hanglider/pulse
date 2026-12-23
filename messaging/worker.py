import itertools
import json
import os
import sys
import time

import pika

CASES = [
    ("mean", [30, 45, 60]),
    ("peak", [48, 71, 33]),
    ("ratio", [36, 80]),
    ("ratio", [42, 0]),
]


def calculate(route, values):
    if (
        not isinstance(values, list)
        or not values
        or any(type(v) not in (int, float) for v in values)
    ):
        raise ValueError("expected numeric samples")
    if route == "mean":
        return sum(values) / len(values)
    if route == "peak":
        return max(values)
    if route == "ratio":
        used, capacity = values
        return round(100 * used / capacity, 2)
    raise ValueError("unknown operation")


def setup(channel):
    channel.exchange_declare("metrics", "direct", durable=True)
    channel.queue_declare("failed", durable=True)
    for route in ("mean", "peak", "ratio"):
        channel.queue_declare(
            route,
            durable=True,
            arguments={
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": "failed",
            },
        )
        channel.queue_bind(route, "metrics", routing_key=route)


def produce(channel):
    channel.confirm_delivery()
    for seq, (route, values) in enumerate(itertools.cycle(CASES), 1):
        body = json.dumps({"id": seq, "values": values})
        channel.basic_publish(
            "metrics",
            route,
            body,
            pika.BasicProperties(content_type="application/json", delivery_mode=2),
            mandatory=True,
        )
        print(f"SENT {route} {body}")
        time.sleep(2)


def handle(channel, method, properties, body):
    route = method.routing_key
    try:
        job = json.loads(body)
        result = calculate(route, job["values"])
        print(f"OK {route} id={job['id']} result={result}")
    except (ValueError, KeyError, TypeError, ArithmeticError) as error:
        print(f"REJECT {route} {body!r} error={error}")
        channel.basic_reject(method.delivery_tag, requeue=False)
    else:
        channel.basic_ack(method.delivery_tag)


def main(role):
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=os.environ["BROKER"],
            credentials=pika.PlainCredentials("lab", "local-demo"),
            connection_attempts=10,
            retry_delay=2,
        )
    )
    channel = connection.channel()
    setup(channel)
    if role == "producer":
        produce(channel)
    elif role == "consumer":
        channel.basic_qos(prefetch_count=1)
        for route in ("mean", "peak", "ratio"):
            channel.basic_consume(route, handle)
        channel.start_consuming()
    elif role == "check":
        method, props, body = channel.basic_get("failed", auto_ack=False)
        if not method:
            raise RuntimeError("DLQ empty")
        print("DLQ", body, props.headers["x-death"])
        channel.basic_nack(method.delivery_tag, requeue=True)
    else:
        raise ValueError(role)
    connection.close()


if __name__ == "__main__":
    main(sys.argv[1])
