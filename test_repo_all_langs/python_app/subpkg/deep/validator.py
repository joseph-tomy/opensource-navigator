import re

from edge_cases.standalone_unicode import Greeter


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.match(email or ""))


def format_greeting(name: str) -> str:
    return Greeter().hello(name)
