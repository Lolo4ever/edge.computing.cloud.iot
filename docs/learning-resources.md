# Learning resources

I only saw titles and snippets of these videos, not their content. Check their quality and the version they cover.

## RabbitMQ core (exchanges, bindings, queues)
- RabbitMQ Explained – Exchanges: https://www.youtube.com/watch?v=o8eU5WiO8fw
- Creating Queue, Exchange and Binding and Publishing Message: https://www.youtube.com/watch?v=oJ5d21UdbBY
- CloudAMQP, Part 4: https://www.cloudamqp.com/blog/part4-rabbitmq-for-beginners-exchanges-routing-keys-bindings/

## RabbitMQ with MQTT
- Serving millions of clients with Native MQTT and MQTT 5.0: https://www.youtube.com/watch?v=pQEk5TIUCoc
  (The Native MQTT implementation no longer proxies via AMQP 0.9.1 internally. Check which version you run.)

## Clustering and quorum queues
- System Design – RabbitMQ Quorum Queues, Nodes, and Clusters: https://www.youtube.com/watch?v=VwGI2rftv20
- Migrating to Quorum Queues with Minimal Code Changes: https://www.youtube.com/watch?v=ODttmCR4Dgc
- Medium: https://medium.com/@thiagosalvatore/my-challenges-deploying-rabbitmq-quorum-queues-b7b981d7a4ba

## MQTT basics
- MQTT Last Will and Testament (HiveMQ MQTT Essentials Part 10): https://www.youtube.com/watch?v=dNy9GEXngoE
- Mosquitto QoS, Retained and Last Will: https://www.youtube.com/watch?v=218wWA6bsdg
- HiveMQ article: https://www.hivemq.com/blog/mqtt-essentials-part-9-last-will-and-testament/

## Raspberry Pi and edge (written only)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9303087/
- https://www.hivemq.com/blog/iot-reading-sensor-data-raspberry-pi-pico-w-micropython-mqtt-node-red/

## Not found as video
Pi cluster setup, Python/paho failover agents and `pause_minority`. Use the official RabbitMQ docs
(network partitions, quorum queues, MQTT plugin) for these.