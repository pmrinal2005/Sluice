"""Run with python -m scripts.test_tamper. Only touches a fresh private schema."""

import json

if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.scratch import rows, scratch


def main():
    with scratch() as s:
        from api.store.evidence import verify_chain

        for seq in range(3):
            s.http.post(
                "/v1/guard/check", json={"sql": "SELECT 1", "seq": seq}
            ).raise_for_status()
        original = rows(s.db)
        assert len(original) == 3

        def check(expected):
            result = verify_chain(rows(s.db))
            print(json.dumps(result))
            assert result == expected

        good = verify_chain(original)
        assert good["verified"]
        check(good)

        def change(verdict):
            assert (
                s.db.execute(
                    "update request_ledger set verdict=%s where trace_id=%s and seq=1",
                    (verdict, original[1]["trace_id"]),
                ).rowcount
                == 1
            )

        try:
            change("stop")
            check(dict(verified=False, first_bad_index=1, reason="row_hash_mismatch"))
        finally:
            change(original[1]["verdict"])
        check(good)


if __name__ == "__main__":
    main()
