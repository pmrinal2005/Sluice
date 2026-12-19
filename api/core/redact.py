import ipaddress
import math
import re
from collections import Counter

from .vault import Vault, current

patterns = {
    "EMAIL": r"[\w.+-]{1,64}@[\w.-]{1,190}\.[a-zA-Z]{2,24}",
    "UPI_VPA": r"[\w.+-]{2,64}@[a-zA-Z]{2,32}",
    "API_KEY": r"(?:sk-|AIza|ghp_|AKIA|xoxb-|Bearer )[\w./+=-]{12,256}",
    "CARD": r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)",
    "PHONE_IN": r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)",
    "AADHAAR": r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)",
    "PAN_IND": r"\b[A-Z]{5}\d{4}[A-Z]\b",
    "IFSC": r"\b[A-Z]{4}0[A-Z0-9]{6}\b",
    "DOB": r"\b(?:\d{2}[-/]\d{2}[-/]\d{4}|\d{4}[-/]\d{2}[-/]\d{2})\b",
    "IPV4": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "APPROVAL": r"[\w+/=-]{24,256}",
}
rx = re.compile("|".join("(?P<" + k + ">" + v + ")" for k, v in patterns.items()))
perm = [
    "0123456789",
    "1576283094",
    "5803796142",
    "8916043527",
    "9453126870",
    "4286573901",
    "2793806415",
    "7046913258",
]


def valid(kind: str, value: str) -> bool:
    if kind == "IPV4":
        try:
            ipaddress.IPv4Address(value)
            return True
        except ValueError:
            return False
    if kind == "APPROVAL":
        return (
            -sum(
                (n / len(value)) * math.log2(n / len(value))
                for n in Counter(value).values()
            )
            >= 3.5
        )
    if kind not in ("CARD", "AADHAAR"):
        return True
    ds = list(map(int, re.sub(r"\D", "", value)[::-1]))
    if kind == "CARD":
        return (
            sum(d if i % 2 == 0 else d * 2 - 9 * (d > 4) for i, d in enumerate(ds)) % 10
            == 0
        )
    c = 0
    for i, d in enumerate(ds):
        v = int(perm[i % 8][d])
        c = (c + (-v if c >= 5 else v)) % 5 + 5 * ((c >= 5) != (v >= 5))
    return c == 0


def detect(text: str) -> list[tuple[str, int, int]]:
    matches = []
    pos = 0
    while m := rx.search(text, pos):
        kind = m.lastgroup or ""
        if valid(kind, m[0]):
            matches.append((kind, m.start(), m.end()))
            pos = m.end()
        elif kind == "CARD":
            # Do not swallow adjacent identifiers when a larger candidate fails Luhn.
            shorter = re.compile(patterns["AADHAAR"]).match(text, m.start())
            if shorter and valid("AADHAAR", shorter[0]):
                matches.append(("AADHAAR", shorter.start(), shorter.end()))
                pos = shorter.end()
            else:
                pos = m.start() + 1
        else:
            pos = m.end()
    return matches


def redact(text: str) -> tuple[str, dict[str, int]]:
    if "⟦" in text or "⟧" in text:
        raise ValueError("reserved delimiter")
    vault = current.get(None)
    if vault is None:
        vault = Vault()
        current.set(vault)
    counts: Counter[str] = Counter()
    parts = []
    pos = 0
    for cls, start, end in detect(text):
        counts[cls] += 1
        key = f"⟦PII:{cls}:{len(vault.values) + 1}⟧"
        vault.put(key, text[start:end])
        parts.extend([text[pos:start], key])
        pos = end
    return "".join(parts) + text[pos:], dict(counts)
