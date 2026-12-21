# NEXA V1 — Portfolio Demonstration

This demonstration presents genuine screenshots of the NEXA desktop application, showcasing local AI inference, registered tool execution, voice interaction, contextual email workflows and human-in-the-loop approval.

The email workflow uses a synthetic recruitment scenario. Email addresses have been redacted for privacy.

## 1. Desktop Dashboard

The expanded PySide6 interface combines conversation, system configuration, registered tools and tool activity.

![Dashboard](assets/01-dashboard.png)

## 2. Compact Mode

A lightweight floating interface provides access to NEXA without requiring the expanded dashboard.

![Compact mode](assets/02-compact-mode.png)

## 3. Local AI Conversation

Natural-language interaction is powered by Qwen3 4B through Ollama.

![General conversation](assets/10-general-conversation.png)

## 4. Voice Interaction

The listening state demonstrates the microphone-enabled voice interface.

![Voice mode](assets/03-voice-mode.png)

This screenshot demonstrates the listening state rather than speech recognition accuracy or end-to-end voice performance.

## 5. Registered Tool Execution

NEXA routes arithmetic requests to its calculator tool and displays the result in the tool activity panel.

![Tool execution](assets/04-tool-execution.png)

## 6. Permission-Controlled Automation

Opening Calculator requires explicit user approval. The demonstrated request was cancelled.

![Application approval](assets/05-app-approval.png)

## 7. Intelligent Email Analysis

NEXA searches interview-related emails and analyses the conversation to identify relevant information, priority, scheduled events and outstanding actions.

![Email analysis](assets/06-email-analysis.png)

## 8. Contextual Email Drafting

NEXA prepares a follow-up email using information from the selected conversation.

![Email draft](assets/07-email-draft.png)

## 9. Conversational Draft Revision

A natural-language instruction revises the pending draft while retaining relevant interview details.

![Email revision](assets/08-email-revision.png)

## 10. Human-in-the-Loop Email Approval

Before transmission, NEXA presents an editable review dialog containing the sender, recipient, subject and message.

![Email approval](assets/09-email-approval.png)

This screenshot demonstrates the approval stage, not successful email delivery.

## Software Testing

The regression suite passed 142 automated tests.

## AI Evaluation

| Metric | Result |
|---|---:|
| Evaluation runs | 12 |
| Distinct synthetic conversations | 11 |
| Fully passed runs | 9/12 |
| Labelled checks passed | 99/102 |
| Labelled check pass rate | 97.06% |
| Security evaluation cases passed | 5/5 |
| Median analysis latency | 5.026 seconds |
| Mean analysis latency | 7.291 seconds |

See the [Phase 11 evaluation report](../evaluations/results/phase11_report.md) for methodology, environment, results and limitations.

The labelled check pass rate is not general model accuracy. Multi-message deadline and outstanding-action reconciliation remain areas for improvement.

## Demonstration Video

[Watch the complete NEXA V1 live demonstration](https://github.com/rewa-d/nexa-ai-assistant/releases/download/v1.0.0/NEXA_V1_Final_Demo.mp4)

The portfolio demonstration features a genuine screen recording of NEXA, including natural voice interaction, local AI inference, tool execution, contextual email drafting, revision and human-in-the-loop approval.

The recording has been edited for pacing, with extended processing pauses shortened and personal email addresses redacted. Actual processing times vary depending on task complexity and hardware.

## Additional Documentation

- [System Architecture](ARCHITECTURE.md)
- [Installation and Setup](SETUP.md)
- [Security and Privacy](SECURITY.md)
