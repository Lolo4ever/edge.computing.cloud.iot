# Why RabbitMQ and not just an MQTT broker?

RabbitMQ also speaks MQTT, so you keep MQTT for devices and gain RabbitMQ's features behind it.

| Need | Plain MQTT broker (e.g. Mosquitto) | RabbitMQ + MQTT plugin |
|---|---|---|
| Clustering / HA | No native clustering, only bridges | Native cluster and replicated quorum queues |
| No single point of failure | Needs external tooling | Built in |
| Isolation of traffic types | One delivery path | Separate queues and consumers |
| Backpressure | Limited | Length caps, TTL, `drop-head`, prefetch, acks |
| Reliable processing | QoS 1 covers delivery to the subscriber | AMQP acks, with redelivery if a worker crashes |
| Scaling workers | Every subscriber gets a copy (shared subscriptions only in MQTT 5) | Competing consumers on one queue |
| Routing | Topics only | Exchanges, bindings, several types |
| Protocol bridging | MQTT only | MQTT for devices, AMQP for services |
| Failure handling | Basic | Dead-letter exchanges, TTL, retries |
| Observability | `$SYS` topics | Management UI, Prometheus, `rabbitmqctl` |
| Multi-site | Bridges | Federation and Shovel |

## Trade-offs
- RabbitMQ is heavier (Erlang) and needs more RAM and CPU than Mosquitto.
- It is more complex to set up (cookies, hostnames, partitions, queue types).
- The MQTT plugin has no QoS 2, and some behaviour (retained messages, sessions, MQTT 5) is version-specific.
- Other clustered MQTT brokers (EMQX, VerneMQ, HiveMQ) are alternatives if you only need MQTT.

**Rule of thumb:** plain MQTT to collect telemetry. RabbitMQ with MQTT when you also need
reliable, scalable, fault-tolerant processing across nodes.