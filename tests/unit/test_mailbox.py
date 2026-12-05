"""Mailbox connect, find and wait against a mocked ImapClient."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from imap_client_lib import ImapClient

from testing_tools.mailbox.mailbox import Mailbox, MailboxError
from testing_tools.mailbox.models import MailFilter, OutgoingMail, SmtpServer

from .test_models import make_message


def make_client(connects: bool = True) -> MagicMock:
    client = MagicMock(spec=ImapClient)
    client.connect.return_value = connects
    client.get_messages.return_value = []
    return client


def ticking_clock(*values: float) -> Callable[[], float]:
    ticks: Iterator[float] = iter(values)
    return lambda: next(ticks)


def test_enter_raises_when_connect_fails() -> None:
    with pytest.raises(MailboxError), Mailbox(make_client(connects=False)):
        pass


def test_exit_disconnects() -> None:
    client = make_client()

    with Mailbox(client):
        client.disconnect.assert_not_called()

    client.disconnect.assert_called_once_with()


def test_find_passes_criteria_and_folder() -> None:
    client = make_client()
    client.get_messages.return_value = [("7", make_message())]

    found = Mailbox(client).find(MailFilter(subject="Summary", folder="Test"))

    client.get_messages.assert_called_once_with(
        ["SUBJECT", "Summary"], folder="Test", include_attachments=False
    )
    assert [summary.uid for summary in found] == ["7"]


def test_find_drops_mails_before_since() -> None:
    client = make_client()
    client.get_messages.return_value = [
        ("2", make_message(sent="Sat, 05 Dec 2026 09:00:00 +0000")),
        ("1", make_message(sent="Sat, 05 Dec 2026 07:00:00 +0000")),
    ]

    found = Mailbox(client).find(MailFilter(since=datetime(2026, 12, 5, 8, 0, tzinfo=UTC)))

    assert [summary.uid for summary in found] == ["2"]


def test_wait_polls_until_count_is_reached() -> None:
    client = make_client()
    client.get_messages.side_effect = [[], [("7", make_message())]]
    sleeps: list[float] = []

    found = Mailbox(client, clock=ticking_clock(0, 1), sleep=sleeps.append).wait(
        MailFilter(), count=1, timeout=60, interval=5
    )

    assert len(found) == 1
    assert sleeps == [5]


def test_wait_returns_what_it_found_on_timeout() -> None:
    client = make_client()
    client.get_messages.return_value = [("7", make_message())]
    sleeps: list[float] = []

    found = Mailbox(client, clock=ticking_clock(0, 30, 61), sleep=sleeps.append).wait(
        MailFilter(), count=2, timeout=60, interval=5
    )

    assert len(found) == 1
    assert sleeps == [5]


def test_wait_with_zero_timeout_checks_once() -> None:
    client = make_client()
    sleeps: list[float] = []

    found = Mailbox(client, clock=ticking_clock(0, 0), sleep=sleeps.append).wait(
        MailFilter(), count=1, timeout=0, interval=5
    )

    assert found == []
    assert sleeps == []
    assert client.get_messages.call_count == 1


MAIL = OutgoingMail(to="demo@example.com", sender="demo@example.com", subject="s", body="b")


def test_send_passes_mail_and_smtp_server() -> None:
    client = make_client()
    client.send_email.return_value = True

    Mailbox(client, smtp=SmtpServer(server="smtp.example.com", port=465)).send(MAIL)

    client.send_email.assert_called_once_with(
        ["demo@example.com"],
        "s",
        "b",
        from_email="demo@example.com",
        smtp_server="smtp.example.com",
        smtp_port=465,
    )


def test_send_raises_when_the_library_reports_failure() -> None:
    client = make_client()
    client.send_email.return_value = False

    with pytest.raises(MailboxError):
        Mailbox(client).send(MAIL)


def test_delete_removes_the_mail_by_uid() -> None:
    client = make_client()
    client.delete_message.return_value = True

    Mailbox(client).delete("7")

    client.delete_message.assert_called_once_with("7")


def test_delete_raises_when_the_library_reports_failure() -> None:
    client = make_client()
    client.delete_message.return_value = False

    with pytest.raises(MailboxError):
        Mailbox(client).delete("7")
