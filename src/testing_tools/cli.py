"""Command line entry: `testing-tools mailbox wait|address|selftest ...`."""

import argparse
import json
import sys
import uuid
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from testing_tools.app_logger import AppLogger
from testing_tools.constants import (
    APP_NAME,
    DEFAULT_FOLDER,
    ENV_PREFIX,
    MSG_ENV_FILE_MISSING,
    MSG_SELFTEST_ARRIVED,
    MSG_SELFTEST_DELETED,
    MSG_SELFTEST_LOGIN_OK,
    MSG_SELFTEST_NOT_ARRIVED,
    MSG_SELFTEST_SENT,
    MSG_SETTINGS_INVALID,
    SELFTEST_BODY,
    SELFTEST_SUBJECT_PREFIX,
    ExitCode,
)
from testing_tools.mailbox.mailbox import Mailbox, MailboxError
from testing_tools.mailbox.models import MailFilter, MailSummary, OutgoingMail
from testing_tools.settings import Settings

_SUMMARIES = TypeAdapter(list[MailSummary])


def _existing_file(value: str) -> Path:
    path = Path(value)
    if not path.is_file():
        raise argparse.ArgumentTypeError(MSG_ENV_FILE_MISSING % value)
    return path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=APP_NAME, description="Tools for testing features.")
    tools = parser.add_subparsers(dest="tool", required=True)
    mailbox = tools.add_parser("mailbox", help="read an IMAP test mailbox")
    commands = mailbox.add_subparsers(dest="command", required=True)
    wait = commands.add_parser("wait", help="wait for mails and print them as JSON")
    wait.add_argument("--to", help="part of the To header")
    wait.add_argument("--from", dest="sender", help="part of the From header")
    wait.add_argument("--subject", help="part of the subject")
    wait.add_argument(
        "--since",
        type=datetime.fromisoformat,
        help="only mails dated at or after this ISO time; local time without a zone",
    )
    wait.add_argument("--count", type=int, default=1, help="mails needed for exit code 0")
    wait.add_argument("--folder", default=DEFAULT_FOLDER)
    wait.set_defaults(handler=_wait)
    address = commands.add_parser("address", help="print the address to send test mails to")
    address.set_defaults(handler=_address)
    selftest = commands.add_parser(
        "selftest", help="check the settings: log in, send a mail to itself, wait, delete it"
    )
    selftest.set_defaults(handler=_selftest)
    for command in (wait, selftest):
        command.add_argument(
            "--timeout", type=float, default=120, help="seconds to wait; 0 checks once"
        )
        command.add_argument("--interval", type=float, default=5, help="seconds between checks")
    for command in (wait, address, selftest):
        command.add_argument(
            "--env-file", type=_existing_file, help=f"file with {ENV_PREFIX}* settings"
        )
        command.add_argument("--verbose", action="store_true", help="log progress to stderr")
    return parser


def _address(args: argparse.Namespace, settings: Settings) -> ExitCode:
    # One plain line, so a bat or shell script can capture it without a JSON parser.
    sys.stdout.write(settings.mailbox_address + "\n")
    return ExitCode.OK


def _selftest(args: argparse.Namespace, settings: Settings) -> ExitCode:
    AppLogger.set_verbose()  # the progress lines are the result of this command
    logger = AppLogger.get()
    address = settings.mailbox_address
    subject = f"{SELFTEST_SUBJECT_PREFIX} {uuid.uuid4()}"
    with Mailbox.from_settings(settings) as mailbox:
        logger.info(MSG_SELFTEST_LOGIN_OK)
        mailbox.send(OutgoingMail(to=address, sender=address, subject=subject, body=SELFTEST_BODY))
        logger.info(MSG_SELFTEST_SENT, address)
        found = mailbox.wait(
            MailFilter(subject=subject), count=1, timeout=args.timeout, interval=args.interval
        )
        if not found:
            logger.error(MSG_SELFTEST_NOT_ARRIVED, args.timeout)
            return ExitCode.TIMEOUT
        logger.info(MSG_SELFTEST_ARRIVED)
        mailbox.delete(found[0].uid)
        logger.info(MSG_SELFTEST_DELETED)
    return ExitCode.OK


def _wait(args: argparse.Namespace, settings: Settings) -> ExitCode:
    mail_filter = MailFilter(
        to=args.to, sender=args.sender, subject=args.subject, since=args.since, folder=args.folder
    )
    with Mailbox.from_settings(settings) as mailbox:
        found = mailbox.wait(
            mail_filter, count=args.count, timeout=args.timeout, interval=args.interval
        )
    # ensure_ascii keeps the output readable for every caller, whatever the console code page.
    mails = _SUMMARIES.dump_python(found, mode="json", by_alias=True)
    sys.stdout.write(json.dumps(mails, indent=2) + "\n")
    return ExitCode.OK if len(found) >= args.count else ExitCode.TIMEOUT


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    logger = AppLogger.get()
    if args.verbose:
        AppLogger.set_verbose()
    try:
        settings = Settings.load(args.env_file)
    except ValidationError as error:
        # Field names only: the error detail could echo a setting's value.
        names = sorted({f"{ENV_PREFIX}{item['loc'][0]}".upper() for item in error.errors()})
        logger.error(MSG_SETTINGS_INVALID, ", ".join(names))
        return ExitCode.ERROR
    try:
        handler: Callable[[argparse.Namespace, Settings], ExitCode] = args.handler
        return handler(args, settings)
    except MailboxError as error:
        logger.error("%s", error)
        return ExitCode.ERROR
