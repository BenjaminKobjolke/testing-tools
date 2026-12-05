"""Read and wait for mails in an IMAP mailbox."""

import time
from collections.abc import Callable
from types import TracebackType
from typing import Self

from imap_client_lib import ImapClient

from testing_tools.app_logger import AppLogger
from testing_tools.constants import MSG_CONNECT_FAILED, MSG_DELETE_FAILED, MSG_SEND_FAILED
from testing_tools.mailbox.models import MailFilter, MailSummary, OutgoingMail, SmtpServer
from testing_tools.settings import Settings


class MailboxError(Exception):
    """The mailbox could not be reached."""


class Mailbox:
    """Context manager around `ImapClient` that finds mails and waits for them."""

    def __init__(
        self,
        client: ImapClient,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        smtp: SmtpServer | None = None,
    ) -> None:
        self._client = client
        self._clock = clock
        self._sleep = sleep
        self._smtp = smtp or SmtpServer()

    @classmethod
    def from_settings(cls, settings: Settings) -> Self:
        return cls(ImapClient(settings.to_account(), AppLogger.get()), smtp=settings.to_smtp())

    def __enter__(self) -> Self:
        if not self._client.connect():
            # ImapClient already logged the server and the reason.
            raise MailboxError(MSG_CONNECT_FAILED)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._client.disconnect()  # type: ignore[no-untyped-call]  # lib method has no hints

    def find(self, mail_filter: MailFilter) -> list[MailSummary]:
        """Return the matching mails that are in the mailbox now, newest first."""
        # shortcut: get_messages returns [] on a fetch error, so a connection lost while
        # waiting looks like "no mail" (exit code 1, not 2). Upgrade when imap_client_lib
        # raises instead of swallowing errors.
        # The lib types criteria as list[str]; imapclient itself also takes the SINCE date.
        messages = self._client.get_messages(
            mail_filter.search_criteria(),  # type: ignore[arg-type]
            folder=mail_filter.folder,
            include_attachments=False,
        )
        summaries = (MailSummary.from_email(uid, message) for uid, message in messages)
        return [summary for summary in summaries if mail_filter.matches(summary)]

    def wait(
        self, mail_filter: MailFilter, count: int, timeout: float, interval: float
    ) -> list[MailSummary]:
        """Poll until `count` mails match or `timeout` seconds passed; return what was found."""
        deadline = self._clock() + timeout
        while True:
            found = self.find(mail_filter)
            if len(found) >= count or self._clock() >= deadline:
                return found
            self._sleep(interval)

    def send(self, mail: OutgoingMail) -> None:
        """Send a mail over SMTP with the mailbox login."""
        sent = self._client.send_email(
            [mail.to],
            mail.subject,
            mail.body,
            from_email=mail.sender,
            smtp_server=self._smtp.server,
            smtp_port=self._smtp.port,
        )
        if not sent:
            raise MailboxError(MSG_SEND_FAILED)

    def delete(self, uid: str) -> None:
        """Delete one mail from the folder of the last find() or wait()."""
        if not self._client.delete_message(uid):
            raise MailboxError(MSG_DELETE_FAILED % uid)
