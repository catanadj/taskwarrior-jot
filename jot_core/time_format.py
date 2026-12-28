"""Shared formatting for local ISO date-time values."""

from __future__ import annotations

from datetime import datetime, timezone
import re


_ISO_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")
_COMPACT_UTC_RE = re.compile(r"^\d{8}T\d{6}Z$")
_LEGACY_LOCAL_RE = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2}) (?P<time>\d{2}:\d{2}:\d{2}) (?P<zone>[A-Za-z]{2,6}|[+-]\d{4})$"
)


def format_local_iso_datetime(value: datetime) -> str:
    """Format a local datetime as ISO 8601 with a full numeric UTC offset."""
    local = value if value.tzinfo is not None else value.astimezone()
    return local.replace(microsecond=0).isoformat(timespec="seconds")


def format_local_time(value: datetime) -> str:
    """Format a local clock time with an explicit numeric UTC offset."""
    local = value if value.tzinfo is not None else value.astimezone()
    offset = local.strftime("%z")
    if len(offset) == 5:
        offset = f"{offset[:3]}:{offset[3:]}"
    return f"{local:%H:%M:%S}{offset}"


def format_utc_iso_datetime(value: datetime) -> str:
    """Format a datetime as the canonical UTC ISO 8601 storage value."""
    utc = value.astimezone(timezone.utc).replace(microsecond=0)
    return utc.isoformat(timespec="seconds").replace("+00:00", "Z")


def format_user_datetime(value: object) -> str:
    """Render stored or legacy timestamps as local ISO 8601 with an offset."""
    if isinstance(value, datetime):
        parsed = value
    else:
        raw = str(value or "").strip()
        if not raw:
            return ""
        if _COMPACT_UTC_RE.fullmatch(raw):
            try:
                parsed = datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            except ValueError:
                return raw
        elif _ISO_DATETIME_RE.match(raw):
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                return raw
        else:
            legacy = _LEGACY_LOCAL_RE.fullmatch(raw)
            if legacy is None:
                return raw
            try:
                naive = datetime.fromisoformat(f"{legacy.group('date')}T{legacy.group('time')}")
            except ValueError:
                return raw
            zone = legacy.group("zone")
            if zone in {"UTC", "GMT"}:
                parsed = naive.replace(tzinfo=timezone.utc)
            elif zone.startswith(("+", "-")):
                try:
                    parsed = datetime.fromisoformat(
                        f"{legacy.group('date')}T{legacy.group('time')}{zone[:3]}:{zone[3:]}"
                    )
                except ValueError:
                    return raw
            else:
                local = naive.astimezone()
                if (local.tzname() or "").casefold() != zone.casefold():
                    return raw
                parsed = local

    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return format_local_iso_datetime(parsed.astimezone())
