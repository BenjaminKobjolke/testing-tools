"""String constants and exit codes shared by all testing tools."""

import re
from enum import IntEnum

APP_NAME = "testing-tools"
ENV_PREFIX = "TESTING_TOOLS_"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"

DEFAULT_FOLDER = "INBOX"
IMAP_ALL = "ALL"
IMAP_TO = "TO"
IMAP_FROM = "FROM"
IMAP_SUBJECT = "SUBJECT"
IMAP_SINCE = "SINCE"

HEADER_TO = "To"
CONTENT_TEXT = "text/plain"
CONTENT_HTML = "text/html"
JSON_KEY_SENDER = "from"

LINK_PATTERN = re.compile(r"""https?://[^\s<>"')\]]+""")
LINK_TRAILING_PUNCTUATION = ".,;:!?"

MSG_CONNECT_FAILED = "Could not connect to the mailbox"
MSG_SEND_FAILED = "Could not send the mail"
MSG_DELETE_FAILED = "Could not delete mail %s"
MSG_SELFTEST_LOGIN_OK = "Step 1/4: IMAP login works"
MSG_SELFTEST_SENT = "Step 2/4: test mail sent to %s"
MSG_SELFTEST_ARRIVED = "Step 3/4: test mail arrived"
MSG_SELFTEST_DELETED = "Step 4/4: test mail deleted"
MSG_SELFTEST_NOT_ARRIVED = "Test mail did not arrive within %s seconds"
SELFTEST_SUBJECT_PREFIX = "testing-tools selftest"
SELFTEST_BODY = "Sent by the testing-tools mailbox self-test. It is deleted after the test."
MSG_SETTINGS_INVALID = "Missing or invalid settings: %s"
MSG_NOT_AN_ADDRESS = "not a mail address"
MSG_ENV_FILE_MISSING = "env file not found: %s"


class ExitCode(IntEnum):
    """Process exit codes of the command line."""

    OK = 0
    TIMEOUT = 1
    ERROR = 2
