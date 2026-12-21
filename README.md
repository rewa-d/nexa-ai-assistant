# NEXA — Neural Executive Assistant

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Platform](https://img.shields.io/badge/Platform-macOS%20Apple%20Silicon-lightgrey)
![LLM](https://img.shields.io/badge/LLM-Qwen3%204B-purple)
![Tests](https://img.shields.io/badge/Tests-142%20Passed-brightgreen)
![Version](https://img.shields.io/badge/Version-1.0-orange)

**A local-first, voice-enabled agentic AI desktop assistant with intelligent tool orchestration and human-in-the-loop automation.**

NEXA combines local large language model inference, natural-language interaction, contextual reasoning, desktop automation and intelligent email workflows within a unified desktop application.

The project explores practical agentic AI engineering, with an emphasis on controlled tool execution, privacy-conscious architecture, structured information extraction and reproducible evaluation.

## Visual demonstration

**[Watch the NEXA V1 live demonstration](https://github.com/rewa-d/nexa-ai-assistant/releases/download/v1.0.0/NEXA_V1_Final_Demo.mp4)**

Explore the [complete portfolio demonstration](docs/DEMO.md) for screenshots of the desktop interface, voice interaction, tool execution and intelligent email workflows.

### Desktop dashboard

![NEXA dashboard](docs/assets/01-dashboard.png)

### Human-in-the-loop automation

![Application permission dialog](docs/assets/05-app-approval.png)

### Intelligent email analysis

![Email conversation analysis](docs/assets/06-email-analysis.png)

### Email review and approval

![Email approval dialog](docs/assets/09-email-approval.png)

The email demonstration uses a synthetic interview scenario. Email addresses have been redacted for privacy.

**Platform compatibility:** NEXA v1.0 supports macOS on Apple Silicon. Windows, Linux and Intel-based Macs are not currently supported.

## Key Features

### Local AI and Agentic Reasoning

- Local inference using Qwen3 4B through Ollama.
- Natural-language conversations.
- Session-based conversational memory.
- Dynamic tool selection and execution.
- Bounded multi-step tool-calling workflows.
- Centralised tool registry and permission controls.

### Desktop Interface

- PySide6 graphical interface.
- Expandable dashboard and compact assistant mode.
- Real-time tool activity monitoring.
- Interactive approval dialogs.
- Conversation history and reset controls.
- Background processing for responsive interaction.

### Voice Interaction

- Local speech recognition using MLX Whisper Medium.
- Voice activity detection.
- Automatic speech segmentation.
- Audio preprocessing and transcription confidence filtering.
- macOS text-to-speech.
- Continuous voice conversation sessions.
- Voice interruption and cancellation controls.

### Desktop Automation

NEXA can select and execute seven registered tools:

| Tool | Function |
|---|---|
| Calculator | Arithmetic and percentage calculations |
| Date and time | Timezone-aware date and time retrieval |
| Currency converter | Currency conversion |
| File search | Read-only project file discovery |
| Application launcher | Permission-controlled macOS application launching |
| Email search | Gmail conversation retrieval |
| Email analyser | Structured email intelligence |

### Intelligent Email Assistant

- Natural-language Gmail search.
- Multi-message conversation analysis.
- Email classification and prioritisation.
- Outstanding action-item extraction.
- Deadline and interview event extraction.
- Detection of suspicious instructions within email content.
- Context-aware email drafting.
- Thread-aware replies.
- Conversational draft revision.
- Explicit visual approval before sending.
- Duplicate-send prevention.
- Handling of uncertain sending outcomes.

Email sending is managed through a dedicated approval-controlled workflow rather than exposed as an unrestricted model-callable tool.

## System Architecture

![NEXA High-Level Architecture](docs/assets/nexa-architecture.png)

```mermaid
flowchart TD
    USER[User] --> INPUT{Interaction Mode}

    INPUT --> GUI[PySide6 Desktop Interface]
    INPUT --> CLI[Command Line]
    INPUT --> VOICE[Voice Controller]

    VOICE --> STT[MLX Whisper]
    STT --> AGENT[Agent Orchestration]
    GUI --> AGENT
    CLI --> AGENT

    AGENT <--> MEMORY[Session Memory]
    AGENT <--> LLM[Ollama / Qwen3 4B]

    AGENT --> ROUTER{Execution Path}

    ROUTER --> TOOLS[Tool Registry]
    ROUTER --> EMAIL[Contextual Email Workflow]

    TOOLS --> CALC[Calculator]
    TOOLS --> TIME[Date and Time]
    TOOLS --> FX[Currency Converter]
    TOOLS --> FILE[File Search]
    TOOLS --> PERMISSION[Application Approval]
    PERMISSION --> APPS[macOS Applications]
    TOOLS --> GMAIL[Gmail Search and Analysis]

    EMAIL --> DRAFT[Draft and Revision]
    DRAFT --> REVIEW[Visual Review]
    REVIEW --> DECISION{User Approval}
    DECISION -->|Approved| SEND[Gmail Send API]
    DECISION -->|Cancelled| CANCEL[No Email Sent]

    AGENT --> OUTPUT[Assistant Response]
    OUTPUT --> GUI
    OUTPUT --> CLI
    OUTPUT --> TTS[macOS Text-to-Speech]
```

For a detailed technical breakdown, see the [System Architecture](docs/ARCHITECTURE.md).

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Large language model | Qwen3 4B |
| Inference runtime | Ollama |
| Agent orchestration | Python and Ollama SDK |
| Desktop interface | PySide6 |
| Speech recognition | MLX Whisper Medium |
| Audio processing | NumPy and SoundDevice |
| Speech synthesis | macOS speech engine |
| Structured data validation | Pydantic |
| Email integration | Gmail API |
| Authentication | Google OAuth 2.0 |
| Automated testing | Python unittest |
| Version control | Git and GitHub |

## Getting Started

### Prerequisites

- Apple Silicon Mac.
- Python 3.12.
- Ollama installed and running.
- Microphone access for voice interaction.
- Internet access for initial model downloads and external services.

### Installation

Clone the repository:

```bash
git clone https://github.com/rewa-d/nexa-ai-assistant.git
cd nexa-ai-assistant
```

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Download the language model:

```bash
ollama pull qwen3:4b
```

### Launch the Desktop Application

```bash
python -m src.desktop.app
```

### Launch the Command-Line Interface

```bash
python -m src.main
```

The desktop application is recommended for voice interaction and approval-controlled actions.

The CLI supports general conversations and tools that do not require an interactive approval dialog.

## Optional Gmail Integration

NEXA uses Google OAuth 2.0 with the following permissions:

- Gmail read-only access.
- Gmail send access.

To configure Gmail:

1. Create a Google Cloud project.
2. Enable the Gmail API.
3. Configure the OAuth consent screen.
4. Create desktop application OAuth credentials.
5. Add the intended account as an authorised test user.
6. Store the downloaded credentials at:

   `~/.config/nexa/credentials.json`

7. Run the authentication module:

```bash
python -m src.email.gmail_auth
```

OAuth tokens are stored locally at:

`~/.config/nexa/token.json`

The configuration directory and token file use restricted filesystem permissions.

The V1 implementation validates the authenticated mailbox against a dedicated demonstration account configured in `src/email/gmail_auth.py`.

Using a different mailbox requires changing the expected account configuration.

Never commit OAuth credentials, access tokens or private email data.

For detailed installation, OAuth configuration and troubleshooting, see the [Installation and Configuration Guide](docs/SETUP.md).

## Example Interactions

### General Assistance

- Explain neural networks in simple terms.
- Calculate 125 multiplied by 48.
- What time is it in Melbourne?
- Convert 100 AUD to AED.
- Find calculator.py in my project.
- Open Calculator.

### Email Intelligence

- Check my internship interview emails.
- Analyse the selected email conversation.
- What actions do I still need to complete?
- Draft a reply thanking the recruiter.
- Make the draft shorter and more professional.
- Read the draft.
- Send the email.

Sending requires explicit visual approval.

## Security and Privacy

NEXA incorporates several application-level safeguards:

- Explicit tool registration.
- Allowlisted desktop application launching.
- User approval before application execution.
- Separate approval-controlled email sending.
- Visual review of email recipient, subject and body.
- Protection of reply metadata.
- Duplicate-send prevention.
- Untrusted email-content handling.
- Prompt-injection detection within email analysis.
- Restricted OAuth token file permissions.
- Sanitised email-tool error messages.
- Bounded tool-execution rounds.
- Temporary conversational memory.

These safeguards reduce operational risk but do not constitute a formal security guarantee.

Core language model inference and speech recognition run locally. Gmail and currency conversion require external network services.

For the detailed threat model, security controls and privacy limitations, see the [Security and Privacy Documentation](docs/SECURITY.md).

## Automated Testing

Run the regression suite:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

Latest verified result:

**142 out of 142 automated regression tests passed.**

Coverage includes:

- Calculator functionality.
- Tool execution.
- Email analysis.
- Email command routing.
- Conversation-state management.
- Draft generation and revision.
- Reply construction.
- Approval enforcement.
- Duplicate-send prevention.
- Email security handling.
- Voice approval cancellation.

## AI Evaluation and Performance

NEXA includes a reproducible evaluation pipeline for local email intelligence.

Run the benchmark:

```bash
python -m evaluations.run_evaluation
```

The evaluation uses synthetic email conversations and does not retrieve or send live Gmail messages.

### Evaluation Results

| Metric | Result |
|---|---:|
| Evaluation runs | 12 |
| Distinct synthetic conversations | 11 |
| Fully passed evaluation runs | 9/12 |
| Individual checks passed | 99/102 |
| Check pass rate | 97.06% |
| Email category classification | 12/12 |
| Security warning classification | 12/12 |
| Security evaluation cases | 5/5 |
| Event datetime extraction | 7/7 |
| Deadline extraction | 6/7 |
| Mean analysis latency | 7.291 seconds |
| Median analysis latency | 5.026 seconds |
| P95 analysis latency | 20.728 seconds |

### Benchmark Environment

| Component | Specification |
|---|---|
| Hardware | Apple MacBook Air M4 |
| Memory | 16 GB |
| Operating system | macOS 15.8.5 |
| Python | 3.12.10 |
| Ollama | 0.40.25 |
| Model | Qwen3 4B |
| Temperature | 0 |
| Context window | 16,384 tokens |
| Execution | Local sequential inference |

### Evaluation Interpretation

The 97.06% result represents the proportion of labelled evaluation checks passed on a small synthetic dataset. It is not a general-purpose model accuracy estimate.

Nine of the twelve evaluation runs passed every applicable check.

The main observed weakness was outstanding-action and deadline reconciliation across multi-message conversations.

Latency measures email analysis rather than complete voice-to-response interaction.

With twelve observations, the nearest-rank P95 equals the maximum recorded latency.

Full evaluation resources:

- [Evaluation report](evaluations/results/phase11_report.md)
- [Machine-readable results](evaluations/results/phase11_results.json)
- [Evaluation runner](evaluations/run_evaluation.py)

## Project Structure

```text
nexa-ai-assistant/
├── src/
│   ├── main.py
│   ├── llm.py
│   ├── desktop/
│   ├── voice/
│   ├── tools/
│   └── email/
├── tests/
├── evaluations/
│   ├── run_evaluation.py
│   └── results/
├── requirements.txt
├── .gitignore
└── README.md
```

| Directory | Responsibility |
|---|---|
| src/desktop | Desktop interface and email approval preview |
| src/voice | Audio capture, transcription and voice interaction |
| src/tools | Registered tools and permission enforcement |
| src/email | Gmail integration, analysis and contextual workflows |
| tests | Automated software regression tests |
| evaluations | Reproducible AI evaluation and benchmarking |

## Known Limitations

- Speech recognition can misinterpret short commands.
- Some conversational email operations use rule-based intent routing.
- Complex multi-message action reconciliation remains imperfect.
- General conversation memory is not persistent across sessions.
- Gmail configuration currently targets a dedicated demonstration mailbox.
- The evaluation dataset is small and synthetic.
- End-to-end voice latency and transcription accuracy have not been benchmarked.
- NEXA v1.0 supports macOS on Apple Silicon only. Windows, Linux and Intel-based Macs are not currently supported.
- Always-on wake-word activation is not a stable V1 feature.

## Future Development

- Cross-platform compatibility for Windows and Linux.
- Optional cloud-based inference through OpenAI and Anthropic Claude APIs.

- Reliable wake-word activation.
- Persistent conversational memory.
- Improved multi-message reasoning.
- Larger and more diverse evaluation datasets.
- Semantic action-item evaluation.
- End-to-end voice performance benchmarking.
- Expanded desktop integrations.
- Improved Gmail configuration for additional users.

## Project Purpose

NEXA was developed as an independent AI engineering portfolio project to explore:

- Agentic AI systems.
- Local LLM deployment.
- Tool orchestration.
- Natural-language interfaces.
- Human-in-the-loop automation.
- Structured information extraction.
- AI security and reliability.
- Reproducible model evaluation.

## Author

**Rewa Dambal**

Master of Artificial Intelligence — RMIT University

AWS Certified AI Practitioner

[GitHub](https://github.com/rewa-d) |
[LinkedIn](https://www.linkedin.com/in/rewa-dambal/)

---

NEXA — Neural Executive Assistant | Version 1.0 Portfolio Prototype
