import re
from datetime import date, datetime, time
from typing import Any, Dict, Optional, Tuple
from flask import jsonify

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")


def error_response(message: str, status_code: int = 400, details: Optional[Any] = None):
    payload: Dict[str, Any] = {"error": message, "status": status_code}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code


def success_response(data: Any = None, message: Optional[str] = None, status_code: int = 200):
    payload: Dict[str, Any] = {}
    if message:
        payload["message"] = message
    if isinstance(data, dict):
        payload.update(data)
    elif data is not None:
        payload["data"] = data
    return jsonify(payload), status_code


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def validate_phone(phone: str) -> bool:
    return bool(phone and PHONE_REGEX.match(phone.strip()))


def parse_date(value: Any) -> Optional[date]:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        return None
    val = value.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


def parse_time(value: Any) -> Optional[time]:
    if isinstance(value, time):
        return value
    if not isinstance(value, str):
        return None
    val = value.strip()
    for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
        try:
            return datetime.strptime(val, fmt).time()
        except ValueError:
            continue
    return None


def times_overlap(start_a: time, end_a: time, start_b: time, end_b: time) -> bool:
    """Return True if [start_a, end_a) and [start_b, end_b) strictly overlap.
    Adjacent slots like 10:00-12:00 and 12:00-14:00 (or 13:00-15:00) do NOT overlap."""
    return start_a < end_b and start_b < end_a


def get_pagination_params(args, default_per_page: int = 20, max_per_page: int = 100) -> Tuple[int, int]:
    try:
        page = max(1, int(args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(args.get("per_page", default_per_page))
        per_page = max(1, min(per_page, max_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page
    return page, per_page

