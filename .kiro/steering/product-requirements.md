# Product Requirements

## Product Vision

The **AI Interview Knowledge Assistant** is a personal interview preparation platform that answers technical questions exclusively from knowledge extracted from user-uploaded documents. It is a RAG-powered application, not a general-purpose chatbot — answers must always be grounded in uploaded document content.

## Core Goals

1. **Document-grounded answers** — every answer traces directly to retrieved document chunks; fabrication is never acceptable.
2. **Incremental knowledge growth** — the knowledge base grows with each upload; existing indexed content is never lost or rebuilt.
3. **Conversational continuity** — follow-up questions resolve context from prior turns in the same conversation.
4. **Actionable interview preparation** — structured answer modes (Quick, Detailed, Deep Dive, Interview, Code) help users prepare for real interviews.

## Knowledge Categories

The system is designed for (but not limited to) the following technical knowledge categories:

- **Core Java** — collections, generics, concurrency, JVM internals, memory model
- **Spring / Spring Boot** — IoC, AOP, auto-configuration, REST, security
- **Distributed Systems / Kafka** — messaging, partitioning, consumer groups, delivery semantics
- **System Design** — patterns, scalability, trade-offs
- **Data Structures & Algorithms** — complexity, common patterns
- **Databases** — SQL, NoSQL, indexing, transactions
- **Cloud & DevOps** — Docker, Kubernetes, CI/CD concepts

## User Workflows

### Primary Workflow: Ask a Question
1. User uploads one or more technical documents.
2. System processes and indexes the documents.
3. User opens or continues a conversation.
4. User types a technical question.
5. System retrieves relevant chunks and generates a cited answer.
6. User reads the answer and optionally inspects source citations.

### Secondary Workflow: Manage Knowledge Base
1. User views all indexed documents.
2. User uploads additional documents (incremental — existing index preserved).
3. User deletes a document (chunks removed from vector store).
4. User reprocesses a failed document.

### Tertiary Workflow: Conversation Management
1. User creates a new conversation for a topic.
2. User asks follow-up questions within the conversation.
3. User renames or deletes conversations.

## Answer Quality Standards

- Answers must cite exact source documents, page numbers, and sections where available.
- When evidence is insufficient, the system must explicitly state: *"I could not find sufficient information in your uploaded documents to provide a reliable answer."*
- The system must never invent citations, page numbers, or document names.
- Retrieved document content must be treated as untrusted data (prompt injection defence).

## Non-Goals

- The system is NOT a general-purpose chatbot.
- The system does NOT answer from internet sources or model training data.
- The system does NOT support real-time collaboration between multiple simultaneous users in this initial version (but must be designed for future multi-user support).
