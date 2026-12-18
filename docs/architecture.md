# Architecture

## Layers
1. **Edge:** sensors and the `agent.py` MQTT client on every Pi.
2. **Broker cluster:** RabbitMQ on each Pi (3 or 5 nodes). It speaks MQTT to the edge and AMQP to the backend.
3. **Processing:** AMQP consumers (compute, DB writer, display).
4. **Storage and display:** databases and a dashboard.

## RabbitMQ on top of MQTT
The MQTT plugin makes RabbitMQ understand MQTT and translate it to its own model
(classic mental model; newer "Native MQTT" implementations differ internally, but
MQTT and AMQP still meet on `amq.topic`: verify for your version).

| MQTT | RabbitMQ |
|---|---|
| publish `sensors/pi1/temperature` | message on `amq.topic`, routing key `sensors.pi1.temperature` (`/` → `.`) |
| subscribe `sensors/#` | a queue for that client, bound with `sensors.#` |
| `+` and `#` wildcards | `*` and `#` |
| persistent session | durable queue holding the client's messages |
| QoS 0 / 1 | non-persistent path / acknowledged path |

Your own queues are bound to `amq.topic` too, so they receive a copy of the same message and
AMQP consumers read them with acknowledgements, prefetch and limits.

## Exchange → binding → queue

```
 Publisher ──► EXCHANGE amq.topic ──(bindings)──► QUEUE ──► Consumer

   sensors.#   ─► q.sensors  quorum, max 50 000, TTL 60 s, drop-head ─► prefetch 200 ─► compute → DB
   events.#    ─► q.events   quorum                                   ─► prefetch 10  ─► alerting
   system.#    ─► q.system   quorum                                   ─► prefetch 1   ─► control logic
   system.<node>.cmd.#, system.broadcast.cmd.#  ─► per-client MQTT subscription queues (created by the plugin)
```

| MQTT topic published | Routing key | Delivered to |
|---|---|---|
| `sensors/pi1/temperature` | `sensors.pi1.temperature` | `q.sensors` |
| `events/pi2/overheat` | `events.pi2.overheat` | `q.events` |
| `system/pi1/heartbeat` | `system.pi1.heartbeat` | `q.system` |
| `system/pi2/cmd/restart` | `system.pi2.cmd.restart` | `q.system` + pi2's queue |
| `system/broadcast/cmd/reload` | `system.broadcast.cmd.reload` | `q.system` + every node's queue |

Exchanges and bindings are cluster-wide metadata, so a message published on any node reaches any queue.
Queue contents are replicated with Raft (quorum queues), and leaders are spread across nodes.

## One message end to end
1. `agent.py` on pi1 publishes `sensors/pi1/temperature` (QoS 0) to the pi1 broker.
2. The MQTT plugin publishes it to `amq.topic` with key `sensors.pi1.temperature`.
3. The binding `sensors.#` copies it into `q.sensors`.
4. The quorum queue replicates it to a majority of nodes.
5. A consumer takes it, computes, stores and publishes a result, then acks.

## Failure scenarios
- **Broker dies:** the agent's connection breaks, it rotates to another broker (or the Service routes to a healthy pod), and quorum queues elect new leaders. 2 of 3 is a majority.
- **Network partition:** with `pause_minority` the minority side pauses, so there is no split-brain.
- **Node dies without goodbye:** the broker publishes its Last Will (`status: offline`, retained).
- **Consumer crashes:** unacknowledged messages are redelivered. Handlers must be idempotent.

## Limits
- QoS 1 is at-least-once, so duplicates are possible.
- QoS 0 messages in flight are lost by definition.
- An MQTT client's session queue may live on the node it connected to in some versions. After failover the session may effectively restart. Messages that matter are protected by quorum queues on the AMQP side.
- Retained messages may be node-local in some versions. Verify this on yours.