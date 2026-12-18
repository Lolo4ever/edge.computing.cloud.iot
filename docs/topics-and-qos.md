# Topics, QoS and queue design

| MQTT topic | Direction | QoS | Retain | Purpose |
|---|---|---|---|---|
| `sensors/<node>/<type>` | node → all | 0 | no | Telemetry. Losing one sample is fine. |
| `events/<node>/<type>` | node → all | 1 | no | Alarms. Must not be lost. |
| `system/<node>/status` | node → all | 1 | yes | online/offline, offline via Last Will |
| `system/<node>/heartbeat` | node → all | 0 | no | Liveness |
| `system/<node>/metrics` | node → all | 0 | no | CPU, temperature, memory |
| `system/<node>/cmd/<action>` | controller → node | 1 | no | Command to one node |
| `system/broadcast/cmd/<action>` | controller → all | 1 | no | Cluster-wide command |
| `system/<node>/reply` | node → controller | 1 | no | Command acknowledgement |
| `results/<node>/<kind>` | compute → display | 1 | no | Processed output |

## Rules
- **No dots** in topic names (`/` becomes `.` internally).
- **Unique, stable `client_id`** per node, with `clean_session=False`.
- **Last Will** on `system/<node>/status`.
- **QoS 1 means duplicates are possible**, so include `msg_id` and deduplicate.
- **No QoS 2** with RabbitMQ's MQTT plugin.

## Queues (isolation instead of priority)
| Queue | Binding | Properties | Consumer prefetch |
|---|---|---|---|
| `q.system` | `system.#` | quorum, durable | 1 |
| `q.events` | `events.#` | quorum, durable | 10 |
| `q.sensors` | `sensors.#` | quorum, max 50 000, TTL 60 s, `drop-head` | 200 |

MQTT has no message priority. Because each traffic type has its own queue and consumer thread,
a telemetry flood fills only `q.sensors`. System and event messages are never delayed behind it.