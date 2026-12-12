"""Email addresses never reach a log, whichever logger, handler or library writes it.

The connected account becomes a stable reference, so support can still follow one account.
"""

import hashlib
import logging
import re
from typing import Any
from urllib.parse import unquote

from auth.passthrough_token_provider import get_passthrough_access_token

_EMAIL_RE = re.compile(r"\w[\w.+%'-]{0,127}(?:@|%40)\w(?:[\w.-]*\w)?")
# Calendar's ``eid`` is the base64 of the event ID and the calendar's address.
_EVENT_LINK_RE = re.compile(r"([?&]eid=)[\w%=-]+")

_base_factory = logging.getLogRecordFactory()


def _reference(match: re.Match[str]) -> str:
    token = get_passthrough_access_token()
    if (
        token
        and token.sub
        and unquote(match.group()).casefold() == token.email.casefold()
    ):
        # Hashes the account ID: a hash of the address could be confirmed by guessing.
        digest = hashlib.sha256(token.sub.encode()).hexdigest()[:12]
        return f"<account:{digest}>"
    return "<email>"


def redact(text: str) -> str:
    if "eid=" in text:
        text = _EVENT_LINK_RE.sub(r"\1<redacted>", text)
    if "@" in text or "%40" in text:
        text = _EMAIL_RE.sub(_reference, text)
    return text


def _redacting_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
    record = _base_factory(*args, **kwargs)
    # uvicorn's access formatter unpacks the args, so they are kept when that is enough.
    if isinstance(record.args, tuple):
        record.args = tuple(
            redact(arg) if isinstance(arg, str) else arg for arg in record.args
        )
    try:
        message = record.getMessage()
    except Exception:
        # A malformed call is reported by the handler, as without this factory.
        return record
    redacted = redact(message)
    if redacted != message:
        record.msg, record.args = redacted, None

    if record.exc_info:
        trace = logging.Formatter().formatException(record.exc_info)
        redacted = redact(trace)
        if redacted != trace:
            # Rich renders exc_info itself and ignores exc_text.
            record.exc_info, record.exc_text = None, redacted
    return record


def install_log_redaction() -> None:
    """A record factory, since FastMCP's and uvicorn's loggers do not reach the root handler."""
    logging.setLogRecordFactory(_redacting_factory)
