# Concepts and glossary

## Messaging basics
| Term | Meaning |
|---|---|
| Message | A piece of data, such as `{"value": 22.5}`. |
| Producer / Consumer | Sends / receives messages. |
| Broker | The server that receives, stores and routes messages. |
| Pub/Sub | Publishers send to a topic and subscribers declare interest. Neither knows the other. |
| Topic | A label like `sensors/pi1/temperature`. |
| Queue | A waiting line of messages inside the broker. |
| Ack | The consumer confirms processing, and the broker then deletes the message. |
| Idempotent | Handling a message twice has the same effect as once. |

## MQTT
- Lightweight pub/sub protocol over TCP (port 1883), made for small devices and unreliable networks.
- **Wildcards:** `+` is one level and `#` is everything below.
- **QoS 0:** at most once. **QoS 1:** at least once. **QoS 2:** exactly once, **not supported by RabbitMQ's MQTT plugin**.
- **Retained message:** the broker keeps the last message on a topic for new subscribers.
- **Last Will and Testament:** a message the broker publishes if the client dies without a clean disconnect.
- **Keepalive:** periodic ping. If it stops, the client is considered dead.
- **client_id:** unique identity. **Persistent session (`clean_session=False`)** keeps subscriptions and queued QoS 1 messages across reconnects.

## RabbitMQ / AMQP
- **Exchange:** the sorting desk that receives messages and routes copies to queues.
- **Routing key:** the label on a message, like `sensors.pi1.temperature`.
- **Binding:** the rule "queue X wants messages from exchange Y matching pattern Z".
- **Topic exchange:** routes by pattern. `*` is one word, `#` is zero or more words, separated by dots.
- **`amq.topic`:** the built-in topic exchange where MQTT and AMQP meet.
- **vhost:** a namespace inside a broker. We use `/`.
- **Durable:** survives a restart. **Prefetch:** the max unacked messages per consumer.
- **TTL:** messages expire. **max-length + `drop-head`:** a capped queue that drops the oldest message.
- **Competing consumers:** several consumers on one queue share the work, and each message goes to one of them.
- **Dead-letter exchange:** receives rejected or expired messages for inspection.

## Clustering
- **Erlang:** the language RabbitMQ is written in. It was designed for fault-tolerant distributed telecom systems.
- **Node:** one running instance, named like `rabbit@pi1`.
- **Erlang cookie:** the shared secret that lets nodes join a cluster. It must be identical.
- **epmd (4369):** the Erlang port mapper. **25672:** inter-node traffic.
- **Cluster:** several brokers acting as one logical broker. Definitions are shared. Queue contents are not, unless replicated.
- **Quorum queue:** a queue replicated across nodes with the **Raft** consensus algorithm. One leader and several followers. A write counts when a majority has it. A failed leader is replaced automatically. With 3 replicas it tolerates 1 failure, and with 5 it tolerates 2.
- **Mirrored classic queues:** the old approach. Deprecated and removed in RabbitMQ 4. Don't use them.
- **Network partition:** nodes are alive but can't reach each other.
- **Split brain:** both sides keep working independently and diverge.
- **`pause_minority`:** a node that sees fewer than half of the cluster pauses itself until the network heals. It needs an odd number of nodes. Consistency is chosen over availability for the paused side.
- **Failover:** automatically switching to a healthy backup. **Backoff:** waiting longer between retries.