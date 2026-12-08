import secrets

_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"


def new_id(prefix: str, length: int = 12) -> str:
    """ID string com prefixo, ex.: evt_3k9x0a2m7q1z."""
    return f"{prefix}_" + "".join(secrets.choice(_ALPHABET) for _ in range(length))
