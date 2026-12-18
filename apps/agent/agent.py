"""Edge agent: runs on every Raspberry Pi.

- connects to the LOCAL broker first, falls back to the others (failover)
- sets a Last Will so the cluster learns when this node dies
- publishes telemetry (QoS 0), alarms (QoS 1), heartbeat and status
- subscribes to its own command topic and the broadcast topic
- ignores duplicate QoS 1 deliveries via msg_id (idempotency)

Config via environment variables:
  NODE_NAME, BROKERS (comma list; in Kubernetes: one Service name), MQTT_PORT,
  RABBIT_USER, RABBIT_PASS
"""
import json
import os
import random
import socket
import threading
import time
import uuid
from collections import deque

import paho.mqtt.client as mqtt

NODE = os.getenv("NODE_NAME", socket.gethostname())
PORT = int(os.getenv("MQTT_PORT", "1883"))
BROKERS = os.getenv("BROKERS", f"{NODE},pi1,pi2,pi3").split(",")   # local broker first
BROKERS = list(dict.fromkeys(b.strip() for b in BROKERS if b.strip()))  # dedupe, keep order
USER = os.getenv("RABBIT_USER", "edge")
PASSWD = os.getenv("RABBIT_PASS", "change-me")

SUBSCRIPTIONS = [                       # (topic filter, QoS)
    (f"system/{NODE}/cmd/#", 1),
    ("system/broadcast/cmd/#", 1),
]

current = {"client": None}
seen_ids = deque(maxlen=10_000)         # bounded memory for duplicate detection
seen_set = set()


def already_seen(msg_id):
    if msg_id in seen_set:
        return True
    if len(seen_ids) == seen_ids.maxlen:
        seen_set.discard(seen_ids[0])
    seen_ids.append(msg_id)
    seen_set.add(msg_id)
    return False


def publish(topic, payload, qos=0, retain=False):
    c = current["client"]
    if c and c.is_connected():
        payload = {"msg_id": str(uuid.uuid4()), "node": NODE, "ts": time.time(), **payload}
        c.publish(topic, json.dumps(payload), qos=qos, retain=retain)


def on_connect(client, userdata, flags, rc, props):
    if rc.is_failure:
        print("connect failed:", rc)
        return
    print(f"[{NODE}] connected to {client._host}")
    client.subscribe(SUBSCRIPTIONS)
    publish(f"system/{NODE}/status", {"state": "online"}, qos=1, retain=True)


def on_message(client, userdata, msg):
    data = json.loads(msg.payload)
    if already_seen(data.get("msg_id")):          # duplicate delivery (QoS 1)
        return
    print(f"[{NODE}] {msg.topic}: {data}")
    if "/cmd/" in msg.topic:
        action = msg.topic.rsplit("/", 1)[-1]
        # ... execute the action here ...
        publish(f"system/{NODE}/reply", {"action": action, "result": "ok"}, qos=1)


def on_disconnect(client, userdata, flags, rc, props):
    print(f"[{NODE}] disconnected ({rc}); switching broker")
    client.disconnect()                  # stops loop_forever, so the outer loop rotates host


def make_client():
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                    client_id=f"{NODE}-agent",       # unique and stable → persistent session
                    clean_session=False)
    c.username_pw_set(USER, PASSWD)
    # Last Will: if this node dies, the broker publishes "offline" for us
    c.will_set(f"system/{NODE}/status",
               json.dumps({"node": NODE, "state": "offline"}), qos=1, retain=True)
    c.on_connect, c.on_message, c.on_disconnect = on_connect, on_message, on_disconnect
    return c


def telemetry_loop():
    n = 0
    while True:
        # Replace the random value with a real sensor reading (I2C, GPIO, serial...)
        publish(f"sensors/{NODE}/temperature",
                {"value": round(20 + random.random() * 5, 2)}, qos=0)
        if n % 5 == 0:
            publish(f"system/{NODE}/heartbeat", {"alive": True}, qos=0)
        if random.random() < 0.02:                   # rare alarm → QoS 1
            publish(f"events/{NODE}/overheat", {"value": 85.0}, qos=1)
        n += 1
        time.sleep(2)


if __name__ == "__main__":
    threading.Thread(target=telemetry_loop, daemon=True).start()

    backoff = 1
    while True:
        for host in BROKERS:                         # failover rotation
            c = make_client()
            current["client"] = c
            try:
                c.connect(host, PORT, keepalive=15)
                backoff = 1
                c.loop_forever()                     # returns after on_disconnect
            except OSError as e:
                print(f"[{NODE}] {host} unreachable: {e}")
        time.sleep(min(backoff, 30))                 # exponential backoff after a full pass
        backoff *= 2