import os
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
CONFIG_DIR = Path.home() / ".config" / "nexa"
CREDENTIALS_PATH = CONFIG_DIR / "credentials.json"
TOKEN_PATH = CONFIG_DIR / "token.json"
EXPECTED_EMAIL = "nexa.ai.demo@gmail.com"

def authenticate_gmail():
    """Authenticate NEXA using Google OAuth 2.0."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)
    credentials = None

    if TOKEN_PATH.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_PATH), SCOPES
        )

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise FileNotFoundError(
                    "Gmail OAuth credentials were not found."
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            credentials = flow.run_local_server(
                host="localhost", port=0
            )

    service = build("gmail", "v1", credentials=credentials)

    profile = service.users().getProfile(userId="me").execute()
    email_address = profile["emailAddress"]

    if email_address.lower() != EXPECTED_EMAIL.lower():
        raise PermissionError(
            f"Incorrect Gmail account. Please use {EXPECTED_EMAIL}."
        )

    if not credentials.has_scopes(SCOPES):
        raise PermissionError("Required Gmail permission was not granted.")

    fd = os.open(
        TOKEN_PATH,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600
    )

    with os.fdopen(fd, "w") as token_file:
        token_file.write(credentials.to_json())

    TOKEN_PATH.chmod(0o600)
    return service

def test_connection():
    """Verify the Gmail API connection."""
    service = authenticate_gmail()
    profile = service.users().getProfile(userId="me").execute()

    print("Gmail authentication successful.")
    print(f"Connected account: {profile['emailAddress']}")
    print(f"Total messages: {profile['messagesTotal']}")
    print(f"Total threads: {profile['threadsTotal']}")
    print("Access level: Read-only")

if __name__ == "__main__":
    test_connection()