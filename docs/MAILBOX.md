# Mailbox

Lets a project check the mails its feature sends. The project asks for the test mail address, sends its mail there, then waits for the mail and reads the result as JSON.

It reads one IMAP mailbox. `mailbox wait` never marks mails as read and never deletes them. Only `mailbox selftest` sends and deletes, and only its own test mail.

## Typical flow

1. Get the address to send to.
2. Remember the current time, then trigger the feature that sends the mail.
3. Wait for the mail and check the JSON.

```bat
set TT=D:\GIT\BenjaminKobjolke\testing-tools\start.bat
for /f %%a in ('%TT% mailbox address --env-file demo-mailbox.env') do set TEST_MAIL=%%a

rem ... send the mail to %TEST_MAIL% ...

%TT% mailbox wait --env-file demo-mailbox.env --to %TEST_MAIL% --subject "Summary" ^
    --since 2026-12-05T08:00:00 --count 2 > mails.json
if errorlevel 1 echo Summary mails did not arrive
```

## Settings

Read from environment variables, or from a file passed with `--env-file`. Environment variables win over the file. `.env.example` lists every key.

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

`TESTING_TOOLS_MAILBOX_ADDRESS` is its own key because the login name is not always the mail address.

One env file describes one mailbox. For two mailboxes, keep two env files and pass the one you need.

## Commands

### `mailbox selftest`

```
testing-tools mailbox selftest [--timeout 120] [--interval 5] [--env-file PATH]
```

Checks that an env file works. `tools\test_mailbox_credentials.bat` runs this command and passes its arguments on. Without arguments it uses the `.env` in the project root.

1. Log in over IMAP.
2. Send a mail from `TESTING_TOOLS_MAILBOX_ADDRESS` to the same address, over SMTP with the IMAP login. The subject is `testing-tools selftest <random id>`.
3. Wait until that mail arrives in `INBOX`.
4. Delete that mail.

Each step is logged on standard error. Nothing is printed on standard output.

| Exit code | Meaning |
|---|---|
| `0` | All four steps worked |
| `1` | The mail was sent but did not arrive within `--timeout` seconds. It is not deleted |
| `2` | Settings, login, sending or deleting failed |

### `mailbox address`

```
testing-tools mailbox address [--env-file PATH] [--verbose]
```

Prints `TESTING_TOOLS_MAILBOX_ADDRESS` as one plain line. It only reads the settings and does not connect to the mailbox.

### `mailbox wait`

```
testing-tools mailbox wait [--to ADDR] [--from ADDR] [--subject TEXT] [--since ISO_DATETIME]
                           [--count 1] [--timeout 120] [--interval 5] [--folder INBOX]
                           [--env-file PATH] [--verbose]
```

| Option | Default | Meaning |
|---|---|---|
| `--to` | none | Part of the `To` header |
| `--from` | none | Part of the `From` header |
| `--subject` | none | Part of the subject |
| `--since` | none | Only mails dated at or after this ISO time |
| `--count` | `1` | Number of matching mails needed for exit code `0` |
| `--timeout` | `120` | Seconds to wait. `0` checks once |
| `--interval` | `5` | Seconds between checks |
| `--folder` | `INBOX` | IMAP folder |
| `--verbose` | off | Log progress to standard error |

Every filter that is set must match. With no filter, all mails in the folder match.

## Output

`mailbox wait` prints a JSON array on standard output, newest mail first. The output is ASCII; other characters are written as `\uXXXX` escapes.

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

| Field | Meaning |
|---|---|
| `uid` | IMAP UID of the mail in its folder |
| `from`, `to`, `subject` | Decoded headers |
| `date` | `Date` header as ISO time, or `null` if it cannot be parsed |
| `text`, `html` | The body parts, or `null` if the mail has none of that type |
| `links` | Every `http` and `https` link from both bodies, in order, without duplicates |

Log messages go to standard error, so standard output is always valid JSON or empty.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success. For `wait`: at least `--count` mails found |
| `1` | `wait` timed out. The mails found so far are still printed |
| `2` | Wrong arguments, missing or invalid settings, or the connection failed. Nothing is printed on standard output |

## Good to know

- **`--since` uses the sender's clock.** It is compared with the `Date` header, which the sending server writes. Without a time zone the value is local time. A mail with an unreadable `Date` header is not filtered out.
- **Use `--since` or a unique subject.** Old mails stay in the mailbox, so a filter on subject alone can match mails from earlier runs.
- **A connection lost while waiting ends as exit code `1`, not `2`.** The IMAP library reports a failed fetch as "no mails".
- **The self-test delete also purges mails that are already flagged as deleted.** It runs a plain IMAP `EXPUNGE` on `INBOX`, so mails that another mail client marked as deleted but has not removed yet are removed too.
- **A mail filter can move the self-test mail.** If a spam or sorting rule moves it out of `INBOX`, the self-test ends with exit code `1`.
- **Non-ASCII filter text** may not match on every server, because the search is sent without a charset.

## Code

| File | Content |
|---|---|
| `src/testing_tools/cli.py` | Arguments, exit codes, JSON output |
| `src/testing_tools/settings.py` | `Settings`: the keys above |
| `src/testing_tools/mailbox/models.py` | `MailFilter` (what to look for), `MailSummary` (one found mail), `OutgoingMail`, `SmtpServer` |
| `src/testing_tools/mailbox/mailbox.py` | `Mailbox`: connect, `find`, `wait`, `send`, `delete` |

IMAP access comes from [imap-client-lib](https://github.com/BenjaminKobjolke/imap_client_python).

## Tests

```
tools\run_tests.bat                unit tests, no network
tools\run_integration_tests.bat    sends a mail to TESTING_TOOLS_MAILBOX_ADDRESS, waits for it, deletes it
tools\test_mailbox_credentials.bat checks an env file with `mailbox selftest`
```

The integration test is skipped when the settings are missing. It reads them from the environment or from `.env` in the project root. It needs SMTP with the same login.
