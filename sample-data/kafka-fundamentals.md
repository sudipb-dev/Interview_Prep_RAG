# Apache Kafka Fundamentals — DEMO DOCUMENT

> ⚠️ **DEMO DOCUMENT — NOT FOR PRODUCTION USE**
> This is a synthetic document created for smoke testing the AI Interview Knowledge Assistant.

---

## Overview

Apache Kafka is a distributed event streaming platform capable of handling trillions of events per day. It was originally developed at LinkedIn and open-sourced in 2011. Kafka is used for building real-time data pipelines and streaming applications.

## Core Concepts

### Topics

A **topic** is a logical channel to which producers publish messages and from which consumers read messages. Topics are:
- **Durable**: Messages are persisted to disk for a configurable retention period (default 7 days).
- **Multi-subscriber**: Multiple consumer groups can read from the same topic independently.
- **Ordered within a partition**: Messages within a single partition are ordered by offset.

### Partitions

Each topic is divided into one or more **partitions**. Partitions are the unit of parallelism and scalability in Kafka.

```
Topic: orders
├── Partition 0: [msg0, msg1, msg2, msg3]
├── Partition 1: [msg0, msg1, msg2]
└── Partition 2: [msg0, msg1, msg2, msg3, msg4]
```

**Benefits of partitioning:**
- Multiple consumers can read from different partitions in parallel.
- Messages with the same key are always routed to the same partition (consistent hashing).
- Each broker in the cluster owns a subset of partitions.

### Offsets

An **offset** is a sequential, monotonically increasing integer that uniquely identifies each message within a partition. Consumers track their position using offsets. This allows:
- **At-least-once delivery**: Re-read messages after failure by committing offsets manually.
- **At-most-once delivery**: Commit offset before processing.
- **Exactly-once semantics**: Available through Kafka Transactions and idempotent producers.

## Producers

Producers publish messages to topics. Key producer configurations:

| Config | Default | Description |
|---|---|---|
| `acks` | `1` | `0`=no ack, `1`=leader ack, `all`=all replicas |
| `retries` | `2147483647` | Retry on transient failures |
| `batch.size` | `16384` | Batch messages before sending |
| `linger.ms` | `0` | Wait time to build a larger batch |

**Message routing:**
- If a key is provided: partition = `hash(key) % numPartitions`
- If no key: round-robin across partitions

## Consumers and Consumer Groups

A **consumer group** is a set of consumers that cooperate to consume a topic. Each partition is assigned to exactly one consumer within the group at any time.

```
Consumer Group: payment-processors
├── Consumer 1 → Partition 0
├── Consumer 2 → Partition 1
└── Consumer 3 → Partition 2
```

**Scaling:** To add parallelism, add consumers to the group (up to the number of partitions). Consumers beyond the partition count will be idle.

### Rebalancing

When a consumer joins or leaves a group, Kafka **rebalances** partition assignments among the remaining consumers. During rebalance, consumption is paused.

## Brokers and Replication

A Kafka **cluster** consists of multiple **brokers**. Each partition has:
- One **leader** broker that handles all reads and writes.
- Zero or more **follower** replicas on other brokers.

The **replication factor** determines how many copies of each partition exist. With `replication.factor=3` and `min.insync.replicas=2`, data is safe even if one broker fails.

## Delivery Semantics

| Semantic | Producer Config | Consumer Behavior |
|---|---|---|
| At-most-once | `acks=0` | Commit before processing |
| At-least-once | `acks=all` | Commit after processing |
| Exactly-once | Idempotent + Transactions | Transactional consumers |

## Kafka vs. Traditional Message Queues

| Feature | Kafka | RabbitMQ / ActiveMQ |
|---|---|---|
| Message retention | Configurable (days/weeks) | Until consumed |
| Message replay | Yes (seek to offset) | No |
| Ordering | Per partition | Per queue |
| Throughput | Millions/sec | Tens of thousands/sec |
| Consumer model | Pull | Push or Pull |

## Common Interview Questions

1. **What is a Kafka partition?** The unit of parallelism. Each partition is an ordered, immutable log. Multiple partitions allow parallel consumption.
2. **What is a consumer group?** A group of consumers sharing the work of consuming a topic, where each partition is assigned to one consumer.
3. **What is an offset?** A sequential integer identifying a message's position within a partition. Consumers commit offsets to track their progress.
4. **What is the difference between at-least-once and exactly-once delivery?** At-least-once commits offset after processing (may replay on failure). Exactly-once uses idempotent producers and transactional APIs.
5. **What is replication in Kafka?** Each partition is replicated across multiple brokers. The leader handles I/O; followers replicate data for fault tolerance.
