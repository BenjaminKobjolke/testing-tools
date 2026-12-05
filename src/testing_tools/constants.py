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
MSG_SETTINGS_INVALID = "Missing or invalid settings: %s"
MSG_NOT_AN_ADDRESS = "not a mail address"
MSG_ENV_FILE_MISSING = "env file not found: %s"


class ExitCode(IntEnum):
    """Process exit codes of the command line."""

    OK = 0
    TIMEOUT = 1
    ERROR = 2
