from typing import Protocol


class Provider(Protocol):
    async def __call__(
        self, tier: str, prompt: str, schema: dict, limit: int, tools: list
    ) -> str: ...
