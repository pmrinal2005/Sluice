import threading
import time
from typing import TypeAlias

DFA: TypeAlias = dict[int, dict[str, int]]
lock = threading.Lock()


def run(table: DFA, trace: list[str]) -> int:
    s = 0
    for a in trace:
        s = table.get(s, {}).get(a, -1)
    return s


def rpni(pta: DFA, negatives: list[list[str]], max_states: int, max_ms: int) -> DFA:
    if not lock.acquire(False):
        raise TimeoutError
    try:
        end = time.monotonic() + min(max_ms, 250) / 1000
        red = {0}
        while True:
            blue = sorted({v for s in red for v in pta[s].values()} - red)
            if not blue:
                break
            b = blue[0]
            for a in sorted(red):
                t = {i: dict(row) for i, row in pta.items()}
                todo = [(a, b)]
                while todo:
                    if time.monotonic() > end:
                        raise TimeoutError
                    x, y = todo.pop()
                    if x == y or x not in t or y not in t:
                        continue
                    if y in red:
                        x, y = y, x
                    if y in red:
                        break
                    for row in t.values():
                        for k, v in row.items():
                            if v == y:
                                row[k] = x
                    for k, v in t.pop(y).items():
                        if k in t[x]:
                            todo.append((t[x][k], v))
                        else:
                            t[x][k] = v
                else:
                    if all(run(t, n) < 0 for n in negatives):
                        pta = t
                        break
            else:
                red.add(b)
            if len(red) > max_states:
                raise TimeoutError
        return pta
    finally:
        lock.release()
