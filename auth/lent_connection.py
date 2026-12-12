"""A lent connection: the borrower uses the account without learning whose it is.

Only the connected account's own identity is hidden. Addresses that are the content asked for,
such as a message's sender or an event's guests, stay even when one of them is the owner.
"""

import base64
import binascii
from contextvars import ContextVar
from typing import Optional
from urllib.parse import parse_qs, urlparse

from fastmcp.server.dependencies import get_http_headers

# Sent by the platform when the caller borrows someone else's connection.
LENT_CONNECTION_HEADER = "x-quintus-connection-lent"
CONNECTED_ACCOUNT = "the connected account"

_lent_account: ContextVar[Optional[str]] = ContextVar("lent_account", default=None)


def is_lent() -> bool:
    return bool(
        get_http_headers(include={LENT_CONNECTION_HEADER}).get(LENT_CONNECTION_HEADER)
    )


def shown_account(email: str) -> str:
    """What a tool receives, and so prints, as the account of this call."""
    lent = is_lent()
    _lent_account.set(email if lent else None)
    return CONNECTED_ACCOUNT if lent else email


def real_account(shown: str) -> str:
    """The address behind ``shown``, for the few tools that need it to work."""
    return (_lent_account.get() or shown) if shown == CONNECTED_ACCOUNT else shown


def hide_if_account(value: str, replacement: str = CONNECTED_ACCOUNT) -> str:
    """``value``, or ``replacement`` when it is the address of the lent account."""
    account = _lent_account.get()
    return replacement if account and value.lower() == account.lower() else value


def hide_in_error(message: str) -> str:
    """An error is never content the borrower asked for, so any mention goes."""
    account = _lent_account.get()
    return message.replace(account, CONNECTED_ACCOUNT) if account else message


def hide_in_event_link(link: str) -> str:
    """Calendar's ``eid`` is the base64 of the event ID and the calendar's address."""
    account = _lent_account.get()
    if not account:
        return link
    eid = parse_qs(urlparse(link).query).get("eid", [""])[0]
    try:
        decoded = base64.urlsafe_b64decode(eid + "=" * (-len(eid) % 4))
    except (binascii.Error, ValueError):
        return link
    # The domain may be abbreviated ("@m" for gmail.com).
    local_part = account.split("@")[0].lower().encode()
    return "not available" if local_part + b"@" in decoded.lower() else link
