# Edge IoT Messaging: RabbitMQ + MQTT on a Raspberry Pi cluster

A fault-tolerant messaging backbone for a **private cloud made of Raspberry Pis**, with
edge computing on top. Sensors publish over **MQTT**, a **clustered RabbitMQ** routes and
replicates the messages, and workers process them close to the data. The system stays
available when a node fails.

Based on the project: *System Architect / Backend Developer, Cloud IoT and Edge Computing*
(Q1–Q3 2022).

> **Status:** reference implementation and learning material. Versions, ports and plugin
> behaviour (QoS 2, retained messages, session placement, Native MQTT) vary between
> RabbitMQ releases. Verify against the docs of the version you pin.

---

## Why this answers "Cloud IoT and Edge Computing"

| Concept | How it appears here |
|---|---|
| **Cloud** | The Pi cluster acts as a private cloud. Resources are pooled, services are decoupled by messaging, and nodes can be added or lost. |
| **IoT** | Sensors and appliances are the data sources. **MQTT** is the lightweight IoT protocol. |
| **Edge** | Brokers, agents and consumers run on the Pis next to the sensors. This gives lower latency, less bandwidth use, data staying on-premises, and operation without internet. |

---

## Architecture

```mermaid
flowchart LR
  subgraph PI1[Raspberry Pi 1]
    S1[Sensors] --> A1[agent.py<br/>MQTT client]
    A1 -->|MQTT 1883| B1[(RabbitMQ<br/>rabbit@pi1<br/>+ MQTT plugin)]
  end
  subgraph PI2[Raspberry Pi 2]
    S2[Sensors] --> A2[agent.py<br/>MQTT client]
    A2 -->|MQTT 1883| B2[(RabbitMQ<br/>rabbit@pi2)]
  end
  subgraph PI3[Raspberry Pi 3]
    C[consumer<br/>compute / DB / display]
    B3[(RabbitMQ<br/>rabbit@pi3)] -->|AMQP 5672| C
  end

  B1 <-->|Erlang dist. 25672| B2
  B2 <-->|Erlang dist. 25672| B3
  B1 <-->|Erlang dist. 25672| B3

  B3 --- X{{amq.topic<br/>topic exchange}}
  X -->|sensors.#| QS[q.sensors<br/>quorum, capped, TTL]
  X -->|events.#| QE[q.events<br/>quorum]
  X -->|system.#| QY[q.system<br/>quorum]
  QS --> C
  QE --> C
  QY --> C
  C --> DB[(Storage)]
  C --> D[Display]
```

```
 Sensor ─► agent.py ──MQTT──► RabbitMQ (MQTT plugin) ──► amq.topic ──bindings──► quorum queues ──AMQP──► consumers ─► DB / Display
                                  ▲   cluster of 3 brokers (Erlang distribution), queues replicated with Raft   │
                                  └──────────────────── clients fail over to any healthy broker ───────────────┘
```

Details: [docs/architecture.md](docs/architecture.md)

### Protocols and ports

| Protocol | Port | Used for |
|---|---|---|
| MQTT 3.1.1 (TCP) | 1883 / 8883 (TLS) | Agents and devices ↔ broker |
| AMQP 0-9-1 | 5672 | Consumers and tooling ↔ broker |
| Erlang distribution + epmd | 25672 / 4369 | Broker ↔ broker (cluster) |
| HTTP management / Prometheus | 15672 / 15692 | Admin UI, monitoring |
| SSH | 22 | Deployment and administration |

### Topics

| MQTT topic | QoS | Retain | Purpose |
|---|---|---|---|
| `sensors/<node>/<type>` | 0 | no | High-frequency telemetry |
| `events/<node>/<type>` | 1 | no | Alarms and thresholds |
| `system/<node>/status` | 1 | yes | online/offline (Last Will) |
| `system/<node>/heartbeat` | 0 | no | Liveness |
| `system/<node>/cmd/<action>` | 1 | no | Command to one node |
| `system/broadcast/cmd/<action>` | 1 | no | Command to all nodes |
| `system/<node>/reply` | 1 | no | Command acknowledgement |

Full table and rules: [docs/topics-and-qos.md](docs/topics-and-qos.md)

**Design notes**
- RabbitMQ's MQTT plugin supports **QoS 0 and 1 only**. QoS 1 is at-least-once, so consumers must be idempotent (`msg_id`).
- MQTT has no message priority. **Priority is achieved by isolation**: separate queues and consumers for `system`, `events` and `sensors`. A telemetry flood can't delay control messages.
- Don't use `.` in MQTT topic names. RabbitMQ maps `/` to `.`.
- Use an **odd number of brokers** (3 or 5) for quorum queues and `pause_minority`.

---

## Repository layout

```
docker/       Option A: Docker Compose, one RabbitMQ per Pi (static cluster config)
kubernetes/   Option B: k3s + RabbitMQ Cluster Operator + Messaging Topology Operator
apps/agent    MQTT client on every Pi (publish, subscribe, Last Will, failover)
apps/consumer AMQP workers, one thread per queue
apps/tools    queue/binding setup for the Docker option
scripts/      install and verification helpers
docs/         concepts, architecture, topics, k8s notes, learning resources
```

---

## Quick start: Option A, Docker Compose (on each Pi)

Requirements: 64-bit OS, Docker, static IPs, SSH access, and ports 1883, 5672, 4369 and 25672 open between the Pis.

```bash
# on pi1 (repeat on pi2 and pi3 with their own env file)
cd docker
cp env/pi1.env.example .env      # edit: cookie (same on all nodes!), passwords, peer IPs
docker compose up -d
docker exec rabbitmq rabbitmqctl cluster_status
```

Create queues and bindings once, from any machine that can reach a broker:
```bash
cd apps/tools
pip install -r requirements.txt
AMQP_HOST=pi1 RABBIT_USER=edge RABBIT_PASS=change-me python setup_queues.py
```

Run the agent on each Pi, and the consumer on one or more:
```bash
cd apps/agent && pip install -r requirements.txt
NODE_NAME=pi1 BROKERS=pi1,pi2,pi3 python agent.py

cd apps/consumer && pip install -r requirements.txt
AMQP_HOSTS=pi3,pi1,pi2 python compute_consumer.py
```

## Quick start: Option B, Kubernetes (k3s)

```bash
./scripts/install_k3s.sh            # run on the Pis, see script header
./scripts/install_operators.sh      # cert-manager + RabbitMQ operators
make k8s-apply                      # kubectl apply -k kubernetes/
kubectl -n edge get pods -o wide
```
Details: [docs/kubernetes.md](docs/kubernetes.md)

## Verify

```bash
./scripts/verify.sh pi1 pi3
```
Then kill a broker (`docker stop rabbitmq`, or `kubectl -n edge delete pod edge-rmq-server-1`)
and check that agents reconnect, messages keep flowing, and the Last Will appears on
`system/+/status`.

---

## Roles and responsibilities (project context)

**System architect**
- Chose the technologies (MQTT, RabbitMQ, clustering, containers, orchestration) and how to use them.
- Designed for fault tolerance: nodes keep communicating when a node fails.
- Designed the topic structure, QoS levels and queue isolation, so sensor and system data are treated differently.

**Backend developer**
- Deployed and configured RabbitMQ brokers on each node.
- Wrote the Python script that connects each Raspberry Pi to an MQTT client and ensures the right subscriptions and topics.
- Operated the nodes with SSH, Linux, TCP/IP, Docker and clustering. Worked in Scrum and used GitHub.

Keywords: Python, MQTT, RabbitMQ, Apache Kafka, Kubernetes, SSH, Unix/Linux, TCP/IP, Clustering, Raspberry Pi, GitHub, Docker, Scrum.

The project description doesn't say where Kafka was used. Here it appears only as an optional bridge for long-term streaming and replay.

---

## Hardware notes
- Pi 4 or 5 with 4–8 GB RAM and a 64-bit OS. 3 GB or less is tight with k3s and RabbitMQ.
- Prefer an SSD over an SD card for broker data.
- Set resource limits so one pod can't starve the others.

## Further reading
[docs/learning-resources.md](docs/learning-resources.md)