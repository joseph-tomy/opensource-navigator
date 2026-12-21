# Self-import edge case
from edge_cases import self_ref


def ping() -> str:
    return "pong"


def echo(msg: str) -> str:
    return f"{self_ref.ping()}:{msg}"
