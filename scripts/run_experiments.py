"""Run all three SQL files against fresh model replay and actual guard decisions."""

import argparse
import json
from pathlib import Path

if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.core import contracts
from scripts.scratch import exercise_pii, replay, rows, scratch


def fixtures(name):
    return map(json.loads, Path(f"corpora/eval/{name}.jsonl").read_text().splitlines())


def evaluate(s):
    s.db.execute(
        "create temp table predictions(kind text, expected boolean, predicted boolean)"
    )

    def add(kind, actual, prediction):
        s.db.execute(
            "insert into predictions values (%s,%s,%s)", (kind, actual, prediction)
        )

    s.http.post(
        "/v1/policies/readonly-sql/mode", json={"mode": "enforce"}
    ).raise_for_status()
    for case in fixtures("rule-adversarial"):
        result = (
            s.http.post("/v1/guard/check", json={"sql": case["sql"]})
            .raise_for_status()
            .json()
        )
        add("rule", case["deny"], result["blocked"])
    d = contracts.learn(
        [
            ["llm:call", "guard:verdict", "agent:finish"],
            ["llm:call", "tool:lookup", "ret:ok"],
            ["llm:call", "tool:lookup", "ret:error"],
        ],
        [
            ["ret:ok"],
            ["ret:error"],
            ["llm:call", "ret:ok"],
            ["llm:call", "ret:error"],
            ["guard:verdict"],
            ["llm:call", "agent:finish"],
            ["agent:finish"],
        ],
    )
    for case in fixtures("dfa-holdout"):
        state = 0
        for event in case["events"]:
            state = d.step(state, event)
            if state < 0:
                break
        add("dfa", not case["allow"], state < 0)
    from api.store.ledger import digest

    s.db.execute(
        "create temp table hashes(trace_id uuid,seq int,digest bytea,primary key(trace_id,seq))"
    )
    for row in rows(s.db):
        s.db.execute(
            "insert into hashes values(%s,%s,%s)",
            (row["trace_id"], row["seq"], bytes.fromhex(digest(row))),
        )


def execute(db, name):
    cur = db.execute(Path(f"scripts/sql/{name}.sql").read_text())
    sets = []
    while True:
        data = cur.fetchall()
        assert data, name
        print(name, *(c.name for c in cur.description))
        for row in data:
            print(*row)
        sets.append(data)
        if not cur.nextset():
            return sets


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--n", type=int, default=1000, choices=range(1, 100001), metavar="N"
    )
    with scratch() as s:
        replay(s, n=parser.parse_args().n)
        replay(s, "chaos3")
        exercise_pii(s)
        evaluate(s)
        headline, tiers, control = execute(s.db, "e1")
        assert sum(r[2] for r in tiers) == headline[0][2] and control[0][2] == 0
        chaos, timeline, recovery = execute(s.db, "e2")
        assert (
            all(chaos[0][-2:]) and recovery[0][-1] and len({r[3] for r in timeline}) > 1
        )
        rules, dfa, links, pii, integrity = execute(s.db, "e3")
        assert rules[0][2] >= 0.95 and rules[0][3] >= 0.9 and dfa[0][1] < 0.02
        assert len(links) == 5 and all(x[-1] for x in links)
        assert len(pii) == 10 and all(x[1] for x in pii) and integrity[0][1]


if __name__ == "__main__":
    main()
