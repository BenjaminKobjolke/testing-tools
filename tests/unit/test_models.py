"""MailFilter criteria and MailSummary parsing."""

from datetime import UTC, date, datetime, timedelta, timezone
from email.message import EmailMessage as RawEmail

from imap_client_lib import EmailMessage

from testing_tools.mailbox.models import MailFilter, MailSummary


def make_message(
    uid: str = "7",
    subject: str = "Summary",
    sent: str = "Sat, 05 Dec 2026 08:01:12 +0100",
    text: str = "Open https://example.com/a?x=1&y=2.",
    html: str
    | None = '<a href="https://example.com/a?x=1&amp;y=2">a</a> <a href="http://b.test/c">b</a>',
) -> EmailMessage:
    raw = RawEmail()
    raw["From"] = "Shop <shop@example.com>"
    raw["To"] = "demo@example.com"
    raw["Subject"] = subject
    raw["Date"] = sent
    raw.set_content(text)
    if html is not None:
        raw.add_alternative(html, subtype="html")
    return EmailMessage.from_bytes(uid, raw.as_bytes(), include_attachments=False)


def test_filter_without_values_searches_all() -> None:
    assert MailFilter().search_criteria() == ["ALL"]


def test_filter_builds_criteria_for_every_value() -> None:
    mail_filter = MailFilter(
        to="demo@example.com",
        sender="shop@example.com",
        subject="Summary",
        since=datetime(2026, 12, 5, 8, 0, tzinfo=UTC),
    )

    assert mail_filter.search_criteria() == [
        "TO",
        "demo@example.com",
        "FROM",
        "shop@example.com",
        "SUBJECT",
        "Summary",
        "SINCE",
        date(2026, 12, 4),
    ]


def test_filter_treats_naive_since_as_local_time() -> None:
    mail_filter = MailFilter(since=datetime(2026, 12, 5, 8, 0))

    assert mail_filter.since is not None
    assert mail_filter.since.tzinfo is not None
    assert mail_filter.since == datetime(2026, 12, 5, 8, 0).astimezone()


def test_summary_from_multipart_message() -> None:
    summary = MailSummary.from_email("7", make_message())

    assert summary.uid == "7"
    assert summary.sender == "Shop <shop@example.com>"
    assert summary.to == "demo@example.com"
    assert summary.subject == "Summary"
    assert summary.date == datetime(2026, 12, 5, 8, 1, 12, tzinfo=timezone(timedelta(hours=1)))
    assert summary.text is not None and "Open https://example.com" in summary.text
    assert summary.html is not None and "href" in summary.html
    assert summary.links == ["https://example.com/a?x=1&y=2", "http://b.test/c"]


def test_summary_from_plain_message_with_bad_date() -> None:
    summary = MailSummary.from_email("8", make_message(sent="not a date", text="hi", html=None))

    assert summary.date is None
    assert summary.html is None
    assert summary.links == []


def test_filter_matches_since_with_time_precision() -> None:
    mail_filter = MailFilter(since=datetime(2026, 12, 5, 7, 30, tzinfo=UTC))
    after = MailSummary.from_email("1", make_message(sent="Sat, 05 Dec 2026 08:31:00 +0100"))
    before = MailSummary.from_email("2", make_message(sent="Sat, 05 Dec 2026 08:29:00 +0100"))

    assert mail_filter.matches(after)
    assert not mail_filter.matches(before)
    assert MailFilter().matches(before)
