"""CLI exit codes and JSON output with a mocked Mailbox."""

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from testing_tools import cli
from testing_tools.constants import ExitCode
from testing_tools.mailbox.mailbox import Mailbox, MailboxError
from testing_tools.mailbox.models import MailFilter, MailSummary
from testing_tools.settings import Settings

from .test_models import make_message

ENV = {
    "TESTING_TOOLS_IMAP_SERVER": "imap.example.com",
    "TESTING_TOOLS_IMAP_USER": "demo@example.com",
    "TESTING_TOOLS_IMAP_PASSWORD": "secret",
    "TESTING_TOOLS_MAILBOX_ADDRESS": "demo@example.com",
}


@pytest.fixture
def no_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ENV:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def box(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    mailbox = MagicMock(spec=Mailbox)
    mailbox.__enter__.return_value = mailbox
    mailbox.__exit__.return_value = None
    mailbox.wait.return_value = []
    monkeypatch.setattr(cli.Mailbox, "from_settings", lambda settings: mailbox)
    return mailbox


def test_found_mail_prints_json_and_exits_ok(
    box: MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    box.wait.return_value = [MailSummary.from_email("7", make_message(subject="Größe"))]

    code = cli.main(["mailbox", "wait", "--subject", "Gr", "--timeout", "3", "--interval", "1"])

    output = capsys.readouterr().out
    assert code == ExitCode.OK
    assert output.isascii()
    mails = json.loads(output)
    assert mails[0]["uid"] == "7"
    assert mails[0]["from"] == "Shop <shop@example.com>"
    assert mails[0]["subject"] == "Größe"
    assert set(mails[0]) == {"uid", "from", "to", "subject", "date", "text", "html", "links"}
    box.wait.assert_called_once_with(MailFilter(subject="Gr"), count=1, timeout=3.0, interval=1.0)


def test_too_few_mails_exit_with_timeout(
    box: MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    box.wait.return_value = [MailSummary.from_email("7", make_message())]

    code = cli.main(["mailbox", "wait", "--count", "2", "--timeout", "0"])

    assert code == ExitCode.TIMEOUT
    assert len(json.loads(capsys.readouterr().out)) == 1


def test_connection_failure_exits_with_error(
    box: MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    box.__enter__.side_effect = MailboxError("no connection")

    code = cli.main(["mailbox", "wait", "--timeout", "0"])

    assert code == ExitCode.ERROR
    assert capsys.readouterr().out == ""


@pytest.mark.usefixtures("no_settings")
def test_missing_settings_exit_with_error(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["mailbox", "wait", "--timeout", "0"])

    assert code == ExitCode.ERROR
    assert capsys.readouterr().out == ""


def test_missing_env_file_is_a_usage_error(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["mailbox", "wait", "--env-file", str(tmp_path / "missing.env")])

    assert exit_info.value.code == ExitCode.ERROR


@pytest.mark.usefixtures("no_settings")
def test_settings_read_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / "box.env"
    env_file.write_text("\n".join(f"{key}={value}" for key, value in ENV.items()), "utf-8")

    settings = Settings.load(env_file)

    assert settings.imap_server == "imap.example.com"
    assert settings.mailbox_address == "demo@example.com"
    assert settings.imap_port == 993
    assert settings.imap_ssl is True
    assert "secret" not in repr(settings)


def test_address_prints_the_mailbox_address(
    box: MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main(["mailbox", "address"])

    assert code == ExitCode.OK
    assert capsys.readouterr().out == "demo@example.com\n"
    box.__enter__.assert_not_called()


@pytest.mark.usefixtures("no_settings")
def test_address_without_settings_exits_with_error(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["mailbox", "address"])

    assert code == ExitCode.ERROR
    assert capsys.readouterr().out == ""


def test_address_that_is_no_mail_address_is_rejected(
    box: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv("TESTING_TOOLS_MAILBOX_ADDRESS", "demo")

    code = cli.main(["mailbox", "address"])

    assert code == ExitCode.ERROR
    assert capsys.readouterr().out == ""
    assert "TESTING_TOOLS_MAILBOX_ADDRESS" in caplog.text


def test_selftest_sends_waits_and_deletes(
    box: MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    box.wait.return_value = [MailSummary.from_email("7", make_message())]

    code = cli.main(["mailbox", "selftest", "--timeout", "3", "--interval", "1"])

    assert code == ExitCode.OK
    assert capsys.readouterr().out == ""
    mail = box.send.call_args.args[0]
    assert mail.to == mail.sender == "demo@example.com"
    assert mail.subject.startswith("testing-tools selftest ")
    box.wait.assert_called_once_with(
        MailFilter(subject=mail.subject), count=1, timeout=3.0, interval=1.0
    )
    box.delete.assert_called_once_with("7")


def test_selftest_times_out_when_the_mail_does_not_arrive(box: MagicMock) -> None:
    code = cli.main(["mailbox", "selftest", "--timeout", "0"])

    assert code == ExitCode.TIMEOUT
    box.delete.assert_not_called()


def test_selftest_send_failure_exits_with_error(box: MagicMock) -> None:
    box.send.side_effect = MailboxError("send failed")

    code = cli.main(["mailbox", "selftest"])

    assert code == ExitCode.ERROR
    box.wait.assert_not_called()


def test_address_has_no_polling_options(box: MagicMock) -> None:
    with pytest.raises(SystemExit):
        cli.main(["mailbox", "address", "--timeout", "3"])
