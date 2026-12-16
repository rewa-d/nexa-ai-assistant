import os
import json
from pathlib import Path
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send"
]

CONFIG_DIR = Path.home() / ".config" / "nexa"
CREDENTIALS_PATH = CONFIG_DIR / "credentials.json"
TOKEN_PATH = CONFIG_DIR / "token.json"
EXPECTED_EMAIL = "nexa.ai.demo@gmail.com"

def load_existing_credentials():
    """Load credentials only when the required scopes are recorded."""
    if not TOKEN_PATH.exists():
        return None

    try:
        with TOKEN_PATH.open("r") as token_file:
            token_data = json.load(token_file)

        stored_scopes = token_data.get("scopes", [])

        if isinstance(stored_scopes, str):
            stored_scopes = stored_scopes.split()

        if not set(SCOPES).issubset(set(stored_scopes)):
            print("Additional Gmail permissions are required.")
            return None

        return Credentials.from_authorized_user_file(
            str(TOKEN_PATH)
        )

    except (OSError, ValueError, TypeError):
        print("Existing Gmail credentials could not be loaded.")
        return None

def request_new_credentials():
    """Request Gmail permissions through Google OAuth."""
    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(
            "Gmail OAuth credentials were not found."
        )

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CREDENTIALS_PATH),
        SCOPES
    )

    return flow.run_local_server(
        host="localhost",
        port=0,
        access_type="offline",
        prompt="consent",
        login_hint=EXPECTED_EMAIL
    )

def validate_scopes(credentials):
    """Verify that the required Gmail permissions are available."""
    granted_scopes = credentials.granted_scopes

    if granted_scopes is None:
        granted_scopes = credentials.scopes or []

    if not set(SCOPES).issubset(set(granted_scopes)):
        raise PermissionError(
            "Required Gmail permissions were not granted."
        )

def save_credentials(credentials):
    """Save OAuth credentials with restricted file permissions."""
    fd = os.open(
        TOKEN_PATH,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600
    )

    with os.fdopen(fd, "w") as token_file:
        token_file.write(credentials.to_json())

    TOKEN_PATH.chmod(0o600)

def authenticate_gmail():
    """Authenticate NEXA with Gmail read and send permissions."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)

    credentials = load_existing_credentials()

    if credentials and not credentials.valid:
        if credentials.refresh_token:
            try:
                credentials.refresh(Request())
            except RefreshError:
                print("Gmail reauthorisation is required.")
                credentials = None
        else:
            credentials = None

    if not credentials or not credentials.valid:
        credentials = request_new_credentials()

    validate_scopes(credentials)

    service = build(
        "gmail",
        "v1",
        credentials=credentials
    )

    profile = service.users().getProfile(
        userId="me"
    ).execute()

    email_address = profile["emailAddress"]

    if email_address.lower() != EXPECTED_EMAIL.lower():
        raise PermissionError(
            f"Incorrect Gmail account. Please use {EXPECTED_EMAIL}."
        )

    save_credentials(credentials)

    return service

def test_connection():
    """Verify Gmail authentication and configured permissions."""
    service = authenticate_gmail()

    profile = service.users().getProfile(
        userId="me"
    ).execute()

    print("Gmail authentication successful.")
    print(f"Connected account: {profile['emailAddress']}")
    print(f"Total messages: {profile['messagesTotal']}")
    print(f"Total threads: {profile['threadsTotal']}")
    print("Access level: Read and send")
    print("Required OAuth scopes:")

    for scope in SCOPES:
        print(f"  - {scope}")

if __name__ == "__main__":
    test_connection()