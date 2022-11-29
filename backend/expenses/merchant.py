import re

_NOISE = re.compile(r"[^a-zа-яіїєґ' ]+")


def merchant_key(description: str) -> str:
    """'SILPO #1234 KYIV' -> 'silpo'. First real word of the description, used as a default rule pattern."""
    words = [w for w in _NOISE.sub(" ", description.lower()).split() if len(w) >= 3]
    if not words:
        raise ValueError("cannot derive a merchant name from this description")
    return words[0]
