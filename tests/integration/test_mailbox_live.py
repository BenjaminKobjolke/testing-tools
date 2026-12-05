"""Live check against a real mailbox. Skipped without TESTING_TOOLS_IMAP_* settings."""

import uuid
from pathlib import Path

import pytest
from imap_client_lib import ImapClient
from pydantic import ValidationError

from testing_tools.mailbox.mailbox import Mailbox
from testing_tools.mailbox.models import MailFilter
from testing_tools.settings import Settings

ENV_FILE = Path(__file__).parents[2] / ".env"

pytestmark = pytest.mark.integration


@pytest.fixture
def settings() -> Settings:
    try:
        return Settings.load(ENV_FILE if ENV_FILE.is_file() else None)
    except ValidationError:
        pytest.skip("no TESTING_TOOLS_IMAP_* settings in the environment or in .env")


def test_wait_finds_a_mail_sent_to_the_own_mailbox(settings: Settings) -> None:
    subject = f"testing-tools {uuid.uuid4()}"
    # Needs SMTP on the matching smtp.* host with the same login.
    sent = ImapClient(settings.to_account()).send_email(
        [settings.mailbox_address], subject, "See https://example.com/check"
    )
    assert sent, "could not send the test mail"

    with Mailbox.from_settings(settings) as mailbox:
        found = mailbox.wait(MailFilter(subject=subject), count=1, timeout=60, interval=5)

    assert len(found) == 1
    assert found[0].subject == subject
    assert found[0].links == ["https://example.com/check"]
