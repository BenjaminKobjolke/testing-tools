"""Central settings, read from TESTING_TOOLS_* environment variables or an env file."""

from pathlib import Path
from typing import Self

from imap_client_lib import Account
from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from testing_tools.constants import APP_NAME, ENV_PREFIX, MSG_NOT_AN_ADDRESS
from testing_tools.mailbox.models import SmtpServer


class Settings(BaseSettings):
    """Connection data of the test mailbox and the address that delivers into it."""

    model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, frozen=True, extra="ignore")

    imap_server: str
    imap_user: str
    imap_password: SecretStr
    # Own key, not imap_user: the login name is not always the mail address.
    mailbox_address: str
    imap_port: int = 993
    imap_ssl: bool = True
    smtp_server: str | None = None
    smtp_port: int = 587

    @field_validator("mailbox_address")
    @classmethod
    def _is_mail_address(cls, value: str) -> str:
        local, _, domain = value.strip().partition("@")
        if not local or not domain:
            raise ValueError(MSG_NOT_AN_ADDRESS)
        return value.strip()

    @classmethod
    def load(cls, env_file: Path | None = None) -> Self:
        """Read the settings; environment variables win over the env file."""
        return cls(_env_file=env_file)

    def to_smtp(self) -> SmtpServer:
        return SmtpServer(server=self.smtp_server, port=self.smtp_port)

    def to_account(self) -> Account:
        """The mailbox as the account object that imap_client_lib expects."""
        return Account(
            name=APP_NAME,
            server=self.imap_server,
            username=self.imap_user,
            password=self.imap_password.get_secret_value(),
            port=self.imap_port,
            use_ssl=self.imap_ssl,
        )
