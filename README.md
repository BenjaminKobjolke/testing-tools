# testing-tools

Command line tools that help projects test their features. Output is JSON, so any project (Python or not, cron job or test suite) can use them.

Tools so far:

- **mailbox** — wait for mails in an IMAP mailbox and read their content.

## Install

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```
git clone https://github.com/BenjaminKobjolke/testing-tools
cd testing-tools
install.bat
```

Or run it without a checkout:

```
uvx --from git+https://github.com/BenjaminKobjolke/testing-tools testing-tools mailbox wait --help
```

## Configuration

Settings come from environment variables or from a file passed with `--env-file`. See `.env.example`.

| Key | Default | Meaning |
|---|---|---|
| `TESTING_TOOLS_IMAP_SERVER` | required | IMAP host |
| `TESTING_TOOLS_IMAP_PORT` | `993` | IMAP port |
| `TESTING_TOOLS_IMAP_USER` | required | Login name |
| `TESTING_TOOLS_IMAP_PASSWORD` | required | Password |
| `TESTING_TOOLS_IMAP_SSL` | `true` | Use SSL |
| `TESTING_TOOLS_MAILBOX_ADDRESS` | required | Mail address that delivers into this mailbox |
| `TESTING_TOOLS_SMTP_SERVER` | IMAP host with `imap` replaced by `smtp` | SMTP host, only used by `mailbox selftest` |
| `TESTING_TOOLS_SMTP_PORT` | `587` | SMTP port |

To check two mailboxes, keep one env file per mailbox.

## Usage: mailbox

Full reference: [docs/MAILBOX.md](docs/MAILBOX.md).

### Check the settings

```
tools\test_mailbox_credentials.bat --env-file demo-mailbox.env
```

Without arguments it uses the `.env` in the project root.

Logs in, sends a mail to the mailbox's own address, waits for it and deletes it. Exit code `0` means the settings work.

### Get the address to send test mails to

```
start.bat mailbox address [--env-file PATH]
```

Prints `TESTING_TOOLS_MAILBOX_ADDRESS` as one plain line. It only reads the settings and does not connect.

```
for /f %%a in ('D:\GIT\BenjaminKobjolke\testing-tools\start.bat mailbox address --env-file demo-mailbox.env') do set TEST_MAIL=%%a
```

### Wait for mails

```
start.bat mailbox wait [--to ADDR] [--from ADDR] [--subject TEXT] [--since ISO_DATETIME]
                       [--count 1] [--timeout 120] [--interval 5] [--folder INBOX]
                       [--env-file PATH] [--verbose]
```

Example: wait up to 2 minutes for two summary mails sent after 08:00.

```
D:\GIT\BenjaminKobjolke\testing-tools\start.bat mailbox wait ^
    --env-file demo-mailbox.env --subject "Summary" --since 2026-12-05T08:00:00 --count 2
```

- All filters must match. `--subject`, `--to` and `--from` match a part of the header.
- `--since` without a time zone is local time. It is compared with the `Date` header that the sender wrote.
- `--timeout 0` checks once and does not wait.
- Mails are only read. They are not marked as read and not deleted.

Standard output is a JSON array, newest mail first:

```json
[
  {
    "uid": "4711",
    "from": "Shop <shop@example.com>",
    "to": "demo@example.com",
    "subject": "Summary",
    "date": "2026-12-05T08:01:12+01:00",
    "text": "Plain text body or null",
    "html": "HTML body or null",
    "links": ["https://example.com/confirm?token=abc"]
  }
]
```

Log messages go to standard error.

| Exit code | Meaning |
|---|---|
| `0` | At least `--count` mails found |
| `1` | Timeout. The mails found so far are still printed |
| `2` | Wrong arguments, missing settings or connection failed |

## Development

```
tools\run_tests.bat                unit tests, no network
tools\run_integration_tests.bat    needs TESTING_TOOLS_IMAP_* in the environment or in .env
update.bat                         upgrade dependencies, then lint, type check and test
```

## Dependencies

- [imap-client-lib](https://github.com/BenjaminKobjolke/imap_client_python) — IMAP access, pinned to a commit
- pydantic, pydantic-settings — settings and JSON models
- Dev: ruff, mypy, pytest
