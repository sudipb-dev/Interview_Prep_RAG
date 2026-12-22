# Java HashMap Internals — DEMO DOCUMENT

> ⚠️ **DEMO DOCUMENT — NOT FOR PRODUCTION USE**
> This is a synthetic document created for smoke testing the AI Interview Knowledge Assistant.

---

## Overview

HashMap is one of the most commonly used data structures in Java. It stores key-value pairs and provides O(1) average-time complexity for `get`, `put`, and `remove` operations. Understanding its internals is essential for Java interviews.

## Internal Data Structure

A HashMap is backed by an array of `Node<K,V>` objects, where each Node represents an entry in the map. The array is called the **bucket array** or **hash table**. Each element of the array is a bucket, and each bucket can hold zero or more entries.

### Node Structure

```java
static class Node<K,V> implements Map.Entry<K,V> {
    final int hash;
    final K key;
    V value;
    Node<K,V> next; // linked list pointer
}
```

When two keys hash to the same bucket (collision), they are chained together using a linked list. In Java 8+, when the number of entries in a single bucket exceeds 8 (the TREEIFY_THRESHOLD), the linked list is converted to a **red-black tree**, improving worst-case performance from O(n) to O(log n).

## Hashing Mechanism

When you call `put(key, value)`, HashMap:

1. Calls `key.hashCode()` to get the raw hash code.
2. Applies a secondary spread/mix function: `hash = (h = key.hashCode()) ^ (h >>> 16)`. This XOR of the high bits into the low bits ensures that hash values differing only in higher bits still spread across buckets.
3. Computes the bucket index: `index = hash & (capacity - 1)`. Since capacity is always a power of 2, this is equivalent to `hash % capacity` but uses bitwise AND for speed.

## Load Factor and Rehashing

The default **initial capacity** is 16 and the default **load factor** is 0.75.

```java
// From HashMap source
static final int DEFAULT_INITIAL_CAPACITY = 1 << 4; // 16
static final float DEFAULT_LOAD_FACTOR = 0.75f;
```

The **threshold** at which the map resizes is `capacity * loadFactor`. When the number of entries exceeds the threshold:

1. A new array with **double the capacity** is allocated.
2. All existing entries are **rehashed** — each entry's bucket index is recomputed for the new capacity.
3. This is an O(n) operation, which is why the amortized cost of `put` is O(1).

### Why 0.75?

A load factor of 0.75 is a compromise between:
- **Time** (lower load factor → fewer collisions → faster lookups)
- **Space** (higher load factor → fewer rehashes → less memory)

## Collision Resolution

HashMap uses **separate chaining** (open hashing). When two keys land in the same bucket:
- Java 7 and earlier: They form a singly linked list.
- Java 8+: Short chains are linked lists; chains exceeding TREEIFY_THRESHOLD (8) become red-black trees.

### Java 8 Tree Conversion

```java
static final int TREEIFY_THRESHOLD = 8;
static final int UNTREEIFY_THRESHOLD = 6;
```

When a bucket is treeified:
- Lookup becomes O(log n) instead of O(n) for the bucket.
- When entries are removed and the tree shrinks below UNTREEIFY_THRESHOLD (6), it reverts to a linked list.

## Null Keys and Values

HashMap allows exactly **one null key**. The null key is always placed in bucket 0. HashMap also allows multiple null values.

```java
map.put(null, "value");        // valid
map.put("key", null);          // valid
map.get(null);                 // returns "value"
```

## Thread Safety

HashMap is **not thread-safe**. For concurrent access:
- Use `Collections.synchronizedMap(new HashMap<>())` for coarse-grained locking.
- Use `ConcurrentHashMap` for fine-grained, lock-striped concurrent access (preferred).

## Common Interview Questions

1. **What is the default initial capacity and load factor?** 16 and 0.75.
2. **What happens when two keys have the same hashCode?** They land in the same bucket and are stored as a linked list (or tree in Java 8+).
3. **Why must you override both equals() and hashCode()?** Keys are located using hashCode to find the bucket, then equals to find the right entry within the bucket.
4. **What is rehashing?** When the number of entries exceeds capacity * loadFactor, the array is doubled and all entries are redistributed.
5. **Is HashMap ordered?** No. For insertion-order use LinkedHashMap; for sorted-key use TreeMap.
