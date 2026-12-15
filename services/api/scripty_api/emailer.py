"""Sign-in email. Development prints the link. Production uses SMTP."""

from __future__ import annotations

import smtplib
from dataclasses import dataclass
from email.message import EmailMessage as SmtpMessage

from scripty_api.settings import Settings, get_settings


@dataclass(frozen=True)
class SentMessage:
    to: str
    url: str


class Outbox:
    def __init__(self) -> None:
        self.messages: list[SentMessage] = []

    def send_magic_link(self, to: str, url: str) -> None:
        self.messages.append(SentMessage(to=to, url=url))


outbox = Outbox()


class ConsoleEmailer:
    def send_magic_link(self, to: str, url: str) -> None:
        print(f"\nScripty development sign-in link for {to}\n{url}\n", flush=True)


class SmtpEmailer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send_magic_link(self, to: str, url: str) -> None:
        if not self._settings.smtp_host:
            raise RuntimeError("SMTP_HOST is not configured")
        message = SmtpMessage()
        message["From"] = self._settings.email_from
        message["To"] = to
        message["Subject"] = "Sign in to Scripty"
        message.set_content(
            "Sign in to Scripty\n\n"
            f"{url}\n\n"
            "This link expires in 20 minutes. If you did not ask for it, ignore this email.\n"
        )
        with smtplib.SMTP(self._settings.smtp_host, self._settings.smtp_port, timeout=20) as smtp:
            if self._settings.smtp_starttls:
                smtp.starttls()
            if self._settings.smtp_username and self._settings.smtp_password:
                smtp.login(self._settings.smtp_username, self._settings.smtp_password)
            smtp.send_message(message)


class Emailer:
    def send_magic_link(self, to: str, url: str) -> None: ...


def get_emailer() -> ConsoleEmailer | SmtpEmailer | Outbox:
    settings = get_settings()
    if settings.email_backend == "console":
        return ConsoleEmailer()
    if settings.email_backend == "outbox":
        return outbox
    if settings.email_backend == "smtp":
        return SmtpEmailer(settings)
    raise RuntimeError(f"Unsupported email backend {settings.email_backend}")
