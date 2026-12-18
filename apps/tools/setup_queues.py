"""Declare the replicated queues and bind them to amq.topic. Run once against any node.

The queues are separate on purpose: system and event traffic can never be delayed by a
telemetry flood. This isolation replaces message priority, which MQTT doesn't have.
"""
import os
import pika

HOST = os.getenv("AMQP_HOST", "pi1")
USER = os.getenv("RABBIT_USER", "edge")
PASSWD = os.getenv("RABBIT_PASS", "change-me")

creds = pika.PlainCredentials(USER, PASSWD)
conn = pika.BlockingConnection(
    pika.ConnectionParameters(HOST, 5672, "/", creds, heartbeat=30))
ch = conn.channel()

QUORUM = {"x-queue-type": "quorum"}

# System/control traffic: small, must always get through
ch.queue_declare("q.system", durable=True, arguments=QUORUM)
ch.queue_bind("q.system", "amq.topic", "system.#")

# Alarms/events: must not be lost
ch.queue_declare("q.events", durable=True, arguments=QUORUM)
ch.queue_bind("q.events", "amq.topic", "events.#")

# Telemetry: high volume, bounded, oldest dropped first so a flood never blocks anything
ch.queue_declare("q.sensors", durable=True, arguments={
    **QUORUM,
    "x-max-length": 50_000,
    "x-overflow": "drop-head",
    "x-message-ttl": 60_000,        # stale telemetry is worthless after 1 min
})
ch.queue_bind("q.sensors", "amq.topic", "sensors.#")

conn.close()
print("queues and bindings ready")