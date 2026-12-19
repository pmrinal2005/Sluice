from array import array
from dataclasses import dataclass

from .rpn import DFA, rpni, run


@dataclass
class Table:
    data: array[int]
    alphabet: dict[str, int]

    def step(self, state: int, event: str) -> int:
        if state < 0 or state >= 64 or event not in self.alphabet:
            return -1
        return self.data[state * 64 + self.alphabet[event]]

    def tools(self, state: int) -> list[str]:
        return [
            k[5:].split("(")[0]
            for k in self.alphabet
            if k.startswith("tool:") and self.step(state, k) >= 0
        ]

    def transitions(self) -> list[dict[str, str | int]]:
        return [
            {"from": s, "to": self.step(s, k), "event": k}
            for s in range(64)
            for k in self.alphabet
            if self.step(s, k) >= 0
        ]


def learn(
    traces: list[list[str]], negatives: list[list[str]], budget: int = 250
) -> Table:
    alphabet = {a: i for i, a in enumerate(sorted({a for t in traces for a in t}))}
    if len(alphabet) > 64:
        raise ValueError

    def trie(order: int) -> DFA:
        ids: dict[tuple[str, ...], int] = {(): 0}
        t: DFA = {0: {}}
        for trace in traces:
            s = 0
            path: tuple[str, ...] = ()
            for a in trace:
                path = (*path, a)[-order:]
                j = ids.setdefault(path, len(ids))
                t[s][a] = j
                t.setdefault(j, {})
                s = j
                if len(t) > 512:
                    raise TimeoutError
        return t

    try:
        t = rpni(trie(0), negatives, 64, budget)
    except TimeoutError:
        t = trie(2)
    if (
        len(t) > 64
        or any(run(t, n) >= 0 for n in negatives)
        or any(run(t, n) < 0 for n in traces)
    ):
        raise ValueError
    states = {a: i for i, a in enumerate(sorted(t))}
    data = array("i", [-1]) * 4096
    for s, row in t.items():
        for k, v in row.items():
            data[states[s] * 64 + alphabet[k]] = states[v]
    return Table(data, alphabet)


def verdict(table: Table, state: int, event: str) -> str:
    return "allow" if table.step(state, event) >= 0 else "stop"
