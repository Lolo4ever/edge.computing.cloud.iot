"""AMQP consumers, one thread (and channel) per queue.

Separate channels mean a slow or flooded sensor consumer can never block system messages.
Run several instances on the same queue to scale: they compete for messages.

Config via environment variables:
  AMQP_HOSTS (comma list; in Kubernetes: the Service name), RABBIT_USER, RABBIT_PASS
"""
import json
import os
import threading
import time

import pika
from pika.exceptions import AMQPConnectionError

HOSTS = [h.strip() for h in os.getenv("AMQP_HOSTS", "pi3,pi1,pi2").split(",") if h.strip()]
USER = os.getenv("RABBIT_USER", "edge")
PASSWD = os.getenv("RABBIT_PASS", "change-me")


def consume(queue, prefetch, handler):
    creds = pika.PlainCredentials(USER, PASSWD)
    # Several hosts for failover: pika tries them in order
    params = [pika.ConnectionParameters(h, 5672, "/", creds, heartbeat=30) for h in HOSTS]
    while True:                                   # reconnect loop
        try:
            conn = pika.BlockingConnection(params)
            ch = conn.channel()
            ch.basic_qos(prefetch_count=prefetch)

            def cb(ch_, method, props, body):
                handler(method.routing_key, json.loads(body))
                ch_.basic_ack(method.delivery_tag)   # ack only after processing

            ch.basic_consume(queue, cb)
            print(f"consuming {queue}")
            ch.start_consuming()
        except AMQPConnectionError as e:
            print(f"{queue}: connection lost ({e}); retrying in 3s")
            time.sleep(3)


def on_system(key, msg):
    print("SYSTEM ", key, msg)


def on_event(key, msg):
    print("EVENT  ", key, msg)


def on_sensor(key, msg):
    pass  # compute averages, push to DB, publish results/<node>/<kind>


if __name__ == "__main__":
    for q, pf, h in (("q.system", 1, on_system),       # handled one at a time, carefully
                     ("q.events", 10, on_event),
                     ("q.sensors", 200, on_sensor)):   # handled in big batches for speed
        threading.Thread(target=consume, args=(q, pf, h), daemon=True).start()
    threading.Event().wait()