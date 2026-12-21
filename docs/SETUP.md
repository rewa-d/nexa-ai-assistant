# NEXA — Installation and Configuration

## 1. Supported Environment

NEXA V1 was developed and evaluated on the following environment:

| Component | Specification |
|---|---|
| Hardware | Apple MacBook Air M4 |
| RAM | 16 GB |
| Operating system | macOS 15.8.5 |
| Python | 3.12.10 |
| Ollama | 0.40.25 |
| Language model | Qwen3 4B |
| Speech recognition | MLX Whisper Medium |

Other Apple Silicon configurations may work but have not
been independently validated.

Windows, Linux and Intel-based Macs are not officially
supported in V1.

## 2. Prerequisites

- Apple Silicon Mac.
- Python 3.12.
- Git.
- Ollama.
- Internet connection for dependency and model downloads.
- Microphone access for voice interaction.

Gmail integration is optional for general assistant usage.

## 3. Clone the Repository

```bash
git clone https://github.com/rewa-d/nexa-ai-assistant.git
cd nexa-ai-assistant
```

## 4. Configure the Python Environment

Create a virtual environment:

```bash
python3.12 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Verify Python:

```bash
python --version
```

## 5. Configure the Local Language Model

Install Ollama from:

https://ollama.com/

Ensure the Ollama application or server is running.

Download the model:

```bash
ollama pull qwen3:4b
```

Verify the installation:

```bash
ollama list
```

Test the model independently:

```bash
ollama run qwen3:4b
```

Enter a sample question to confirm inference is working.

Exit the Ollama interactive session using:

```text
/bye
```

## 6. Launch NEXA

### Desktop Application

```bash
python -m src.desktop.app
```

The desktop interface is recommended for:

- Voice interaction.
- Tool activity monitoring.
- Application approval.
- Email drafting and visual review.
- Approval-controlled email sending.

### Command-Line Interface

```bash
python -m src.main
```

The CLI supports general conversations and compatible
tools but does not provide the desktop approval interface.

## 7. Voice Configuration

NEXA uses local speech recognition through MLX Whisper.

The configured model is:

```text
mlx-community/whisper-medium-mlx
```

The model may be downloaded automatically during
the first transcription request.

The first voice interaction may therefore take longer
than subsequent interactions.

### Microphone Permissions

Open macOS:

System Settings > Privacy & Security > Microphone

Allow microphone access for the application hosting
the Python process, such as Terminal or PyCharm.

### Text-to-Speech

NEXA uses the native macOS speech engine.

Test system speech independently:

```bash
say "NEXA voice system is ready."
```

Always-on wake-word activation is not a stable V1 feature.

## 8. Optional Gmail Integration

NEXA integrates with Gmail through Google OAuth 2.0
and the Gmail API.

### 8.1 Create a Google Cloud Project

Open Google Cloud Console:

https://console.cloud.google.com/

Create a new project dedicated to the integration.

### 8.2 Enable the Gmail API

Navigate to APIs and Services.

Locate and enable the Gmail API.

### 8.3 Configure OAuth Consent

Configure the OAuth application and consent settings.

For development or testing, add the intended Gmail
account as an authorised test user where required.

### 8.4 Create OAuth Credentials

Create an OAuth client with the application type:

Desktop application

Download the client credentials JSON file.

### 8.5 Store Credentials Locally

Create the configuration directory:

```bash
mkdir -p ~/.config/nexa
chmod 700 ~/.config/nexa
```

Place the downloaded OAuth credentials file at:

```text
~/.config/nexa/credentials.json
```

Restrict file permissions:

```bash
chmod 600 ~/.config/nexa/credentials.json
```

Do not place credentials inside the Git repository.

### 8.6 Configure the Expected Gmail Account

NEXA V1 validates the authenticated Gmail account
against the expected demonstration mailbox.

The account is configured using EXPECTED_EMAIL in:

```text
src/email/gmail_auth.py
```

Developers using their own test mailbox must update
this value in their local copy before authentication.

This account restriction is intentional in the
current prototype.

A dedicated test mailbox is recommended.

### 8.7 Authenticate Gmail

Run:

```bash
python -m src.email.gmail_auth
```

Complete the Google OAuth consent process in the browser.

NEXA requests the following scopes:

- gmail.readonly
- gmail.send

Successful authentication creates:

```text
~/.config/nexa/token.json
```

The application restricts the token file permissions
to owner-only access.

### 8.8 Verify the Integration

After successful authentication, launch the desktop
application:

```bash
python -m src.desktop.app
```

Try a read-only email request first.

For example:

```text
Check my interview emails.
```

Use synthetic or non-sensitive demonstration emails
when testing drafting and sending.

Always inspect the recipient, subject and message
body before approving an email.

## 9. Credential Management

Never commit or share:

- OAuth client credentials.
- Access tokens.
- Refresh tokens.
- Private email exports.
- Sensitive screenshots.
- Personal mailbox contents.

The repository excludes common credential and
private-data filenames through .gitignore.

Credentials are stored outside the repository.

### Reauthentication

If OAuth authentication expires or becomes invalid,
rerun:

```bash
python -m src.email.gmail_auth
```

If necessary, revoke the application's access through
the Google Account security settings and remove the
local token before authenticating again.

## 10. Run Automated Tests

From the repository root:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

The latest verified regression suite contains
142 passing tests.

## 11. Run the AI Evaluation

Ensure Ollama is running and Qwen3 4B is installed.

Run:

```bash
python -m evaluations.run_evaluation
```

The evaluation uses synthetic email conversations.

It does not require Gmail credentials and does not
retrieve or send live Gmail messages.

Results are generated under:

```text
evaluations/results/
```

See the published evaluation report:

[Phase 11 Evaluation](../evaluations/results/phase11_report.md)

## 12. Troubleshooting

| Problem | Suggested action |
|---|---|
| Ollama connection error | Verify Ollama is running |
| Model not found | Run ollama pull qwen3:4b |
| Missing Python package | Activate the virtual environment and reinstall dependencies |
| Desktop application fails to start | Check Python and PySide6 installation |
| Microphone unavailable | Review macOS microphone permissions |
| First transcription is slow | Allow initial model download and loading |
| No spoken response | Test the macOS say command |
| Gmail credentials missing | Check the configuration directory |
| Gmail account rejected | Verify EXPECTED_EMAIL |
| OAuth permission error | Check consent settings and granted scopes |
| Email sending cancelled | Review the approval dialog and workflow state |
| Slow inference | Close unnecessary resource-intensive applications |

## 13. Reproducibility Limitations

The documented environment represents the development
and evaluation machine.

Performance may vary across hardware, operating system
versions and model runtime versions.

A clean installation on an independent machine has
not yet been verified.

Language model responses may also vary between runs.

## 14. Additional Documentation

- [Project README](../README.md)
- [System Architecture](ARCHITECTURE.md)
- [AI Evaluation Report](../evaluations/results/phase11_report.md)

---

NEXA V1 — Installation and Configuration
Author: Rewa Dambal
