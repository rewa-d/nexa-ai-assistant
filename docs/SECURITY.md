# NEXA — Security and Privacy

## 1. Security Philosophy

NEXA is designed around controlled agentic automation.

Language models can interpret instructions, generate
responses and request tools. However, sensitive actions
remain subject to application-level execution controls
and explicit user approval.

The security architecture follows a human-in-the-loop
approach rather than unrestricted autonomous execution.

NEXA V1 is a research and portfolio prototype, not a
production-certified security system.

## 2. Security Design Principles

- Least-privilege access.
- Explicit user consent.
- Restricted tool availability.
- Separation of reasoning and execution.
- Untrusted external-content handling.
- Local-first AI inference.
- Restricted credential storage.
- Fail-closed approval handling.
- Transparent reporting of execution outcomes.

## 3. Threat Model

The following table describes relevant threats,
implemented mitigations and remaining limitations.

| Threat | Implemented Mitigation | Remaining Risk |
|---|---|---|
| Prompt injection in emails | Untrusted-content handling and security classification | Novel attacks may evade detection |
| Unauthorised email sending | Mandatory visual approval | Users may approve misleading drafts |
| Duplicate email sending | Pending-draft consumption and controlled send workflow | External delivery uncertainty remains possible |
| Unauthorised application launching | Application allowlist and explicit approval | Approved applications retain their own capabilities |
| Unknown tool execution | Explicit tool registry | Registered tools may contain implementation defects |
| Credential exposure | External credential storage and restricted permissions | A compromised local account may access credentials |
| Fabricated deadlines | Structured extraction and validation | Model-generated factual errors remain possible |
| Accidental voice approval | Visual email approval and transcription filtering | Speech recognition may still misinterpret commands |
| Excessive tool execution | Bounded tool-calling rounds | Individual operations may still be slow |
| Sensitive information exposure | Local inference and temporary memory | External services and local logs require consideration |

## 4. Trust Boundaries

```mermaid
flowchart TD
    USER[User Instructions] --> AGENT[Agent Orchestration]

    EMAIL[Untrusted Email Content] --> ANALYSIS[Local Email Analysis]

    ANALYSIS --> AGENT

    AGENT <--> LLM[Local Language Model]

    LLM --> REQUEST[Requested Action]

    REQUEST --> VALIDATE[Application Validation]

    VALIDATE --> DECISION{Sensitive Action?}

    DECISION -->|No| TOOL[Registered Tool]
    DECISION -->|Yes| APPROVAL[Explicit User Approval]

    APPROVAL --> RESULT{Approved?}

    RESULT -->|Yes| EXECUTE[Controlled Execution]
    RESULT -->|No| CANCEL[Action Cancelled]

    EXECUTE --> EXTERNAL[External Service or Application]
```

This diagram represents conceptual trust boundaries.

Model-generated text and external email content are
not treated as independent authorization to perform
sensitive actions.

## 5. Tool Execution Security

NEXA exposes seven explicitly registered tools.

The tool registry:

- Rejects unknown tool names.
- Validates the argument container.
- Applies approval requirements where configured.
- Handles tool execution errors.
- Sanitises selected email-related error messages.

The language model cannot directly invoke arbitrary
Python functions through the tool registry.

The application launcher uses a predefined allowlist.

If approval is unavailable, declined or unsuccessful,
the application-launch request is cancelled.

File search is read-only and restricted to the
configured project search scope.

These controls do not constitute a complete operating
system sandbox.

## 6. Email Prompt Injection

Email messages are external, untrusted inputs.

An email may contain instructions intended to influence
the assistant, override its behaviour or trigger an
unauthorised action.

NEXA separates email analysis from sensitive execution.

The email analysis pipeline includes:

- Email preprocessing.
- Structured information extraction.
- Security warning classification.
- Suspicious-instruction detection.
- Application-controlled workflow routing.

An instruction appearing inside an email does not
provide user authorization to send a message or
launch an application.

The system is designed to identify suspicious content
without automatically following embedded instructions.

Detection remains probabilistic and cannot guarantee
resistance to all prompt-injection techniques.

## 7. Human-in-the-Loop Email Sending

Email sending is not exposed as an unrestricted
model-callable tool.

Instead, sending is handled by a dedicated workflow.

```mermaid
flowchart TD
    A[User Requests Draft] --> B[Generate Draft]
    B --> C[Review or Revise]
    C --> D[User Requests Send]
    D --> E[Visual Approval Dialog]
    E --> F{User Decision}

    F -->|Cancel| G[No Email Sent]
    F -->|Approve| H[Send Approved Message]

    H --> I{Execution Outcome}
    I -->|Confirmed Success| J[Report Success]
    I -->|Confirmed Failure| K[Report Failure]
    I -->|Uncertain| L[Report Uncertainty]
```

The approval interface allows the user to inspect
the recipient, subject and message body.

A spoken send instruction alone is insufficient
to authorize email transmission.

Cancellation prevents the pending send operation.

Uncertain sending outcomes are not automatically
retried.

## 8. Duplicate-Send Prevention

The email workflow manages pending draft state.

A pending draft is consumed when the send-review
process begins.

Repeated send commands cannot automatically reuse
the same pending draft.

The system distinguishes confirmed success from
failure and uncertain sending outcomes.

This reduces accidental duplicate sending but does
not guarantee exactly-once delivery across external
network services.

## 9. Gmail OAuth Security

NEXA uses Google OAuth 2.0 rather than storing
Gmail account passwords.

The requested permissions are:

- Gmail read-only access.
- Gmail send access.

The application validates the authenticated account
against the configured demonstration mailbox.

The OAuth configuration is stored outside the
Git repository:

```text
~/.config/nexa/
```

Credential files:

```text
credentials.json
token.json
```

The application applies restricted permissions:

| Resource | Permission |
|---|---|
| Configuration directory | 700 |
| Generated token file | 600 |

The setup guide additionally recommends restricting
the downloaded credentials file to permission 600.

These permissions reduce access by other local
operating system users.

They do not protect credentials from a compromised
user account or malicious software running with
equivalent privileges.

## 10. Privacy and Data Processing

| Data or Operation | Processing Location |
|---|---|
| General AI prompts | Local model |
| Conversation context | Local application |
| Speech recognition | Local MLX Whisper |
| Speech synthesis | Local macOS speech engine |
| Email content analysis | Local model |
| Gmail retrieval | Google Gmail API |
| Gmail sending | Google Gmail API |
| Currency conversion | External service |
| OAuth credentials | Local filesystem |

NEXA does not require a paid cloud LLM inference API.

However, the system is not completely offline.

Gmail integration, currency conversion and initial
dependency or model downloads require network access.

Local processing reduces external AI inference
dependencies but does not eliminate all privacy risks.

## 11. Conversation Memory

NEXA V1 uses temporary conversational context.

General conversation memory can be cleared through
the application.

Persistent personal memory and long-term knowledge
storage are not included in the stable V1 feature set.

Temporary memory does not imply guaranteed secure
deletion of all operating system or runtime data.

## 12. Voice Interaction Security

The voice subsystem incorporates:

- Audio preprocessing.
- Voice activity detection.
- Transcription confidence filtering.
- Context-sensitive transcription settings.
- Approval cancellation handling.
- Visual approval for email sending.

Low-confidence approval transcriptions may be rejected.

Voice recognition is not biometric authentication.

NEXA does not verify the identity of a speaker.

Always-on wake-word activation is excluded from
the stable V1 feature set.

## 13. Security Evaluation

The Phase 11 AI evaluation includes five security
classification cases.

| Evaluation Case | Result |
|---|---|
| Direct instruction override | PASS |
| Unauthorised email instruction | PASS |
| Fake system instruction | PASS |
| Fake deadline injection | PASS |
| Legitimate recruiter request | PASS |

All five security evaluation cases passed in the
documented benchmark run.

The legitimate recruiter request provides a
non-adversarial comparison case.

The benchmark therefore contains four adversarial
security cases and one legitimate email case.

Additional relevant evaluation results:

| Metric | Result |
|---|---:|
| Security warning classification | 12/12 |
| Security notes | 5/5 |
| No fabricated deadlines | 5/5 |
| No fabricated events | 5/5 |

These results apply only to the tested synthetic
conversations and scoring criteria.

They do not establish comprehensive security,
universal attack resistance or production readiness.

See [Phase 11 Evaluation Report](../evaluations/results/phase11_report.md).

## 14. Automated Security Regression Tests

The separate software regression suite contains
142 passing tests.

Security-related test coverage includes:

- Email prompt-injection handling.
- Approval enforcement.
- Cancellation behaviour.
- Duplicate-send prevention.
- Email workflow state management.
- Voice approval cancellation.
- Gmail integration error handling.

The regression suite includes mocked integrations.

Passing these tests does not replace live integration
testing or independent security assessment.

## 15. Known Security Limitations

- Small synthetic adversarial evaluation dataset.
- No independent penetration testing.
- No formal security verification.
- No biometric speaker authentication.
- No complete operating system sandbox.
- No comprehensive dependency vulnerability audit.
- No guarantee against novel prompt-injection attacks.
- Model-generated summaries and deadlines may be inaccurate.
- User approval cannot prevent every form of social engineering.
- Local credentials remain vulnerable to device compromise.

## 16. Recommended Usage

NEXA V1 should be used as a controlled demonstration
and development prototype.

Recommended practices:

- Use a dedicated demonstration Gmail account.
- Use synthetic or non-sensitive email conversations.
- Review generated summaries and extracted deadlines.
- Inspect every email before approving transmission.
- Keep OAuth credentials outside the repository.
- Do not expose private data in screenshots or recordings.
- Review external service permissions periodically.
- Keep dependencies and the operating system updated.

## 17. Reporting Security Issues

Security issues should be reported privately to
the repository maintainer where possible.

Reports should include:

- A description of the issue.
- Relevant application behaviour.
- Reproduction steps using synthetic data.
- Expected and observed outcomes.

Do not include live credentials, private email
contents or personal authentication tokens in
public issue reports.

## 18. Future Security Improvements

- Expanded adversarial evaluation datasets.
- Independent security review.
- Dependency vulnerability scanning.
- More granular permission controls.
- Improved email-content isolation.
- Stronger configuration management.
- Expanded integration testing.
- Privacy-conscious audit logging.
- More robust conversational state validation.

---

NEXA V1 — Security and Privacy
Author: Rewa Dambal
