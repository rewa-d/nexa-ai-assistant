# NEXA — System Architecture

![NEXA High-Level Architecture](assets/nexa-architecture.png)


## 1. Overview

NEXA is a modular, local-first agentic AI desktop assistant
designed for macOS and Apple Silicon.

The system combines probabilistic language model reasoning
with application-controlled tool execution, conversational
state management and human-in-the-loop approval.

Its architecture separates intelligence from execution,
allowing sensitive external actions to remain under
explicit user control.

## 2. Design Objectives

- Local language model inference.
- Modular and extensible architecture.
- Natural-language and voice interaction.
- Controlled agentic tool execution.
- Context-aware email intelligence.
- Human approval for sensitive actions.
- Privacy-conscious credential management.
- Reproducible testing and evaluation.

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> GUI[Desktop Interface]
    U --> CLI[Command-Line Interface]
    U --> MIC[Microphone]

    MIC --> VAD[Voice Activity Detection]
    VAD --> STT[MLX Whisper]
    STT --> VC[Voice Controller]

    GUI --> AGENT[Agent Orchestration]
    CLI --> AGENT
    VC --> AGENT

    AGENT <--> MEMORY[Session Memory]
    AGENT <--> LLM[Ollama / Qwen3 4B]

    AGENT --> ROUTER{Execution Path}

    ROUTER --> REGISTRY[Tool Registry]
    ROUTER --> EMAIL[Email Workflow]

    REGISTRY --> TOOLS[General Tools]
    REGISTRY --> PERMISSION[Application Approval]
    REGISTRY --> SEARCH[Gmail Search and Analysis]

    PERMISSION --> APPS[macOS Applications]

    EMAIL --> DRAFT[Draft Management]
    DRAFT --> REVIEW[Visual Approval]
    REVIEW --> DECISION{Approved?}

    DECISION -->|Yes| SEND[Gmail Send API]
    DECISION -->|No| CANCEL[Cancel Action]

    AGENT --> RESPONSE[Assistant Response]
    RESPONSE --> GUI
    RESPONSE --> CLI
    RESPONSE --> TTS[Text-to-Speech]
```

This diagram represents the logical architecture rather
than an exact runtime call graph.

## 4. Component Responsibilities

| Component | Responsibility |
|---|---|
| Desktop interface | Graphical interaction and approval dialogs |
| CLI | Text-based interaction |
| Voice controller | Voice session coordination |
| Speech recognition | Local audio transcription |
| Agent orchestration | Request handling and model interaction |
| Session memory | Temporary conversational context |
| Tool registry | Tool availability and permission enforcement |
| Email analyser | Structured information extraction |
| Email conversation | Selected thread and draft state |
| Email workflow | Draft review and controlled sending |
| Gmail authentication | OAuth authorization and account validation |
| Evaluation runner | Reproducible model evaluation |

## 5. Agentic Tool Execution

NEXA exposes seven registered tools to the language model.

The model can request tools based on the user's natural-language
instructions. Application code validates tool requests and
controls their execution.

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent
    participant L as Local LLM
    participant R as Tool Registry
    participant T as Tool

    U->>A: Natural-language request
    A->>L: Context and available tools
    L-->>A: Tool request
    A->>R: Tool name and arguments
    R->>R: Validate request

    opt Approval required
        R->>U: Request permission
        U-->>R: Approve or decline
    end

    alt Execution permitted
        R->>T: Execute function
        T-->>R: Tool result
    else Execution denied
        R->>R: Return cancellation
    end

    R-->>A: Execution outcome
    A->>L: Tool result
    L-->>A: Final response
    A-->>U: Assistant response
```

Multiple tool-calling rounds are supported within a bounded
execution loop.

Unknown tools are rejected. Application launching requires
explicit approval and is restricted to an allowlist.

## 6. Voice Processing Pipeline

```mermaid
flowchart LR
    A[Microphone] --> B[Audio Capture]
    B --> C[Voice Activity Detection]
    C --> D[Audio Preprocessing]
    D --> E[MLX Whisper Medium]
    E --> F[Transcript Filtering]
    F --> G[Voice Controller]
    G --> H[Agent]
    H --> I[Response]
    I --> J[macOS Speech Engine]
```

The speech recognition pipeline uses:

- 16 kHz audio sampling.
- Audio normalisation.
- Silence and invalid-sample handling.
- Audio padding.
- Transcription confidence filtering.
- Context-sensitive transcription settings.
- Local MLX Whisper inference.

The voice subsystem supports interruption and cancellation
handling during assistant interactions.

Always-on wake-word activation is excluded from the stable
V1 feature set.

## 7. Email Intelligence Pipeline

Email intelligence is implemented as a dedicated subsystem
within the general-purpose assistant.

```mermaid
flowchart TD
    A[User Email Request] --> B[Gmail Search]
    B --> C[Conversation Retrieval]
    C --> D[Email Preprocessing]
    D --> E[Local LLM Analysis]
    E --> F[Structured Output Validation]
    F --> G[Security Assessment]
    G --> H[Assistant Response]
```

The analysis pipeline extracts information including:

- Email category.
- Priority.
- Response requirements.
- Outstanding actions.
- Deadlines.
- Interview and event details.
- Suspicious embedded instructions.
- Conversation summaries.

Email content is treated as untrusted external data.

The local model performs probabilistic information extraction.
Structured validation improves output consistency but does not
guarantee factual correctness.

## 8. Contextual Email Workflow

NEXA maintains temporary email conversation state to support
multi-turn interactions.

A user can select an email conversation, request a draft,
revise the draft and review it before sending.

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> ThreadSelected: Select conversation
    ThreadSelected --> DraftPrepared: Generate draft
    DraftPrepared --> DraftPrepared: Revise draft
    DraftPrepared --> AwaitingApproval: Request send
    AwaitingApproval --> Cancelled: Decline
    AwaitingApproval --> Sending: Approve
    Sending --> Sent: Confirmed success
    Sending --> Uncertain: Uncertain outcome
    Sending --> Failed: Confirmed failure
    Cancelled --> ThreadSelected
    Sent --> ThreadSelected
    Uncertain --> ThreadSelected
    Failed --> ThreadSelected
```

The diagram describes the conceptual workflow rather than
literal state names in the implementation.

A pending draft is consumed when the send-review process begins.
Repeated send commands cannot automatically reuse that draft.

## 9. Human-in-the-Loop Email Sending

```mermaid
sequenceDiagram
    participant U as User
    participant W as Email Workflow
    participant D as Draft Generator
    participant P as Visual Preview
    participant G as Gmail Sender

    U->>W: Draft a reply
    W->>D: Thread context and instruction
    D-->>W: Generated draft
    W-->>U: Draft preview

    opt Revision requested
        U->>W: Revise draft
        W-->>U: Updated draft
    end

    U->>W: Request sending
    W->>P: Open approval dialog

    alt User cancels
        P-->>W: Cancelled
        W-->>U: No email sent
    else User approves
        P-->>W: Approved draft
        W->>G: Send approved message
        G-->>W: Sending outcome
        W-->>U: Report outcome
    end
```

The Gmail sender is intentionally excluded from the
general model-accessible tool registry.

Final email approval requires visual user interaction.
A spoken instruction alone does not authorize sending.

Uncertain sending outcomes are not automatically retried.

## 10. Local and External Processing

| Operation | Processing Location |
|---|---|
| Language model inference | Local |
| Speech recognition | Local |
| Speech synthesis | Local |
| Conversation memory | Local |
| Calculator | Local |
| Date and time | Local |
| File search | Local |
| Application launching | Local |
| Email analysis | Local |
| Gmail retrieval and sending | External API |
| Currency conversion | External service |

NEXA is local-first rather than completely offline.

## 11. Security Boundaries

The architecture distinguishes between:

1. User instructions.
2. Model-generated tool requests.
3. Untrusted external email content.
4. Application-controlled execution.
5. Explicitly approved external actions.
6. Locally stored authentication credentials.

The application enforces tool availability and approval
requirements independently of model-generated text.

These safeguards reduce risk but do not constitute a
formally verified security boundary.

## 12. Testing and Evaluation

NEXA separates software reliability testing from
probabilistic AI evaluation.

### Software Regression Testing

The verified regression suite passed 142 of 142 tests.

Tests cover deterministic functionality, mocked integrations,
email workflows, security handling and approval cancellation.

### AI Evaluation

The Phase 11 benchmark contains 12 evaluation runs
across 11 distinct synthetic conversations.

| Metric | Result |
|---|---:|
| Fully passed runs | 9/12 |
| Labelled checks passed | 99/102 |
| Check pass rate | 97.06% |
| Security evaluation cases passed | 5/5 |
| Mean analysis latency | 7.291 seconds |
| Median analysis latency | 5.026 seconds |

The evaluation does not establish general model accuracy
or comprehensive resistance to prompt injection.

The main observed weakness is multi-message action and
deadline reconciliation.

See [Evaluation Report](../evaluations/results/phase11_report.md).

## 13. Engineering Trade-offs

### Local Model Inference

Benefits:
- Reduced dependence on paid inference APIs.
- Local processing of model inputs.
- Greater control over the inference environment.

Limitations:
- Hardware-dependent latency.
- Local resource consumption.
- Reasoning limitations of a small language model.

### Hybrid Agent Orchestration

Benefits:
- Combines flexible natural-language reasoning with
  deterministic application controls.
- Separates sensitive execution from model decisions.
- Supports modular tool integration.

Limitations:
- Rule-based routing can miss unfamiliar command phrasing.
- Additional complexity in conversational state management.

### Human-in-the-Loop Automation

Benefits:
- Reduces accidental external actions.
- Gives users visibility into sensitive operations.
- Allows cancellation before execution.

Limitations:
- Additional interaction steps.
- Reduced autonomy for sensitive workflows.

### Temporary Memory

Benefits:
- Simpler session management.
- Reduced persistence of sensitive conversational information.

Limitations:
- Context is lost when sessions are reset.
- No persistent personal knowledge base in V1.

## 14. Future Architecture Extensions

- Reliable wake-word activation.
- Persistent conversational memory.
- Improved multi-message reasoning.
- Expanded desktop tool integrations.
- More configurable Gmail authentication.
- Semantic evaluation of extracted actions.
- End-to-end voice performance benchmarking.
- Larger adversarial evaluation datasets.

---

NEXA V1 — System Architecture
Author: Rewa Dambal
