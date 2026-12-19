import re
import time
from contextvars import ContextVar
from dataclasses import dataclass, field


@dataclass
class Vault:
    values: dict[str, str] = field(default_factory=dict)
    expires: float = field(default_factory=lambda: time.monotonic() + 60)

    def put(self, placeholder: str, value: str) -> None:
        if len(self.values) >= 1000 or placeholder in self.values:
            raise ValueError("vault limit")
        self.values[placeholder] = value

    def rehydrate(self, text: str) -> tuple[str, int]:
        keys = re.findall("⟦PII:[A-Z_0-9:]{1,48}⟧", text)
        missing = len(set(keys) ^ self.values.keys()) + len(keys) - len(set(keys))
        if time.monotonic() > self.expires:
            missing += len(keys)
        if missing or text.count("⟦") != len(keys) or text.count("⟧") != len(keys):
            return "", max(1, missing)
        return re.sub("⟦PII:[A-Z_0-9:]{1,48}⟧", lambda m: self.values[m[0]], text), 0

    def zeroize(self) -> None:
        self.values.clear()


current: ContextVar[Vault] = ContextVar("vault")
