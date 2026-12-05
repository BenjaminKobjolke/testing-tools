"""Typed boundary of the mailbox: what to look for and what was found."""

import html as html_lib
from datetime import UTC, date, datetime, timedelta
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime
from typing import Self

from imap_client_lib import EmailMessage
from pydantic import BaseModel, ConfigDict, Field, field_validator

from testing_tools.constants import (
    CONTENT_HTML,
    CONTENT_TEXT,
    DEFAULT_FOLDER,
    HEADER_TO,
    IMAP_ALL,
    IMAP_FROM,
    IMAP_SINCE,
    IMAP_SUBJECT,
    IMAP_TO,
    JSON_KEY_SENDER,
    LINK_PATTERN,
    LINK_TRAILING_PUNCTUATION,
)


class MailSummary(BaseModel):
    """One mail, reduced to what a test needs to check."""

    model_config = ConfigDict(frozen=True)

    uid: str
    sender: str = Field(serialization_alias=JSON_KEY_SENDER)
    to: str
    subject: str
    date: datetime | None
    text: str | None
    html: str | None
    links: list[str]

    @classmethod
    def from_email(cls, uid: str, message: EmailMessage) -> Self:
        text = message.get_body(CONTENT_TEXT)
        html = message.get_body(CONTENT_HTML)
        return cls(
            uid=uid,
            sender=message.from_address,
            to=str(make_header(decode_header(message.raw_message.get(HEADER_TO, "")))),
            subject=message.subject,
            date=_parse_date(message.date),
            text=text,
            html=html,
            links=_extract_links(text, html),
        )


class SmtpServer(BaseModel):
    """Where to send mails. Without a server, imap_client_lib derives it from the IMAP host."""

    model_config = ConfigDict(frozen=True)

    server: str | None = None
    port: int = 587


class OutgoingMail(BaseModel):
    """One plain text mail to send."""

    model_config = ConfigDict(frozen=True)

    to: str
    sender: str
    subject: str
    body: str


class MailFilter(BaseModel):
    """Which mails to look for. Every value that is set must match."""

    model_config = ConfigDict(frozen=True)

    to: str | None = None
    sender: str | None = None
    subject: str | None = None
    since: datetime | None = None
    folder: str = DEFAULT_FOLDER

    @field_validator("since")
    @classmethod
    def _naive_since_is_local_time(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.astimezone()
        return value

    def search_criteria(self) -> list[str | date]:
        """IMAP search criteria for the server side of the filter."""
        criteria: list[str | date] = []
        for key, value in (
            (IMAP_TO, self.to),
            (IMAP_FROM, self.sender),
            (IMAP_SUBJECT, self.subject),
        ):
            if value:
                criteria += [key, value]
        if self.since is not None:
            # IMAP SINCE knows only days in the server's time zone; ask one day early,
            # matches() then applies the exact time.
            criteria += [IMAP_SINCE, (self.since.astimezone(UTC) - timedelta(days=1)).date()]
        return criteria or [IMAP_ALL]

    def matches(self, summary: MailSummary) -> bool:
        """Client side of the filter: the exact `since` time."""
        return self.since is None or summary.date is None or summary.date >= self.since


def _parse_date(value: str) -> datetime | None:
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _extract_links(text: str | None, html: str | None) -> list[str]:
    source = f"{text or ''}\n{html_lib.unescape(html or '')}"
    links = (link.rstrip(LINK_TRAILING_PUNCTUATION) for link in LINK_PATTERN.findall(source))
    return list(dict.fromkeys(links))
