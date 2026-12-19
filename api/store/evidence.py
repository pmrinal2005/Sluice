import datetime as dt
import hashlib
import hmac
import json
import os
import uuid
from typing import Any

import zstandard

from api.core.merkle import merkle_root
from api.settings import SECRET

from . import blob, ledger, pg


def encode(v: Any) -> bytes:
    return json.dumps(v, sort_keys=True, separators=(",", ":")).encode()


def verify_chain(rows: list[ledger.Row]) -> dict[str, Any]:
    for i, r in enumerate(rows):
        if ledger.digest(r) != r["row_hash"] or (
            i and r["prev_hash"] != rows[i - 1]["row_hash"]
        ):
            return dict(verified=False, first_bad_index=i, reason="row_hash_mismatch")
    return dict(
        verified=True,
        root=merkle_root([bytes.fromhex(r["row_hash"]) for r in rows]).hex(),
    )


async def export(report: dict[str, Any]) -> str:
    i = str(uuid.uuid4())
    now = dt.datetime.now(dt.UTC)
    prefix = f"{os.getenv('SLUICE_ENV', 'dev')}/demo/evidence/{now:%Y/%m}/{i}/"
    rows = (await ledger.recent(5000))[::-1]
    digest = verify_chain(rows)
    if not digest["verified"]:
        raise ValueError("chain corrupt")
    z = zstandard.ZstdCompressor().compress
    dag = await pg.query(
        "select encode(node_hash,'hex'),encode(parent_hash,'hex'),seq,event_type,encode(args_digest,'hex'),encode(out_digest,'hex') from trajectories where tenant='demo' limit 5000"
    )
    files = {
        "ledger.ndjson.zst": z(b"".join(encode(r) + b"\n" for r in rows)),
        "sim_report.json": encode(report),
        "replay_trace.ndjson.zst": z(
            b"".join(encode(x) + b"\n" for x in report.get("timeline", []))
        ),
        "trajectory_dag.json.zst": z(encode(dag)),
    }
    manifest = encode(
        {
            "id": i,
            "root": digest["root"],
            "files": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
        }
    )
    sig = hmac.digest(SECRET, manifest, "sha256")
    for k, v in {
        **files,
        "manifest.json": manifest,
        "signature.json": encode({"hmac": sig.hex()}),
    }.items():
        await blob.object_io(prefix + k, v)
    await pg.query(
        "insert into evidence_bundles(id,tenant,run_id,object_key,signature) values(%s,'demo',%s,%s,%s)",
        (i, report.get("id"), prefix, sig),
    )
    await pg.query(
        "insert into ledger_anchors values('demo',%s,%s,%s) on conflict do nothing",
        (now.date(), bytes.fromhex(digest["root"]), prefix + "manifest.json"),
    )
    return i


async def verify(i: uuid.UUID) -> dict[str, Any]:
    rows = await pg.query(
        "select object_key,signature from evidence_bundles where id=%s", (i,)
    )
    bad = dict(verified=False, first_bad_index=0, reason="signature_mismatch")
    if not rows:
        return bad
    prefix, sig = rows[0]
    raw = await blob.object_io(prefix + "manifest.json")
    if not hmac.compare_digest(
        hmac.digest(SECRET, raw, "sha256"), sig
    ) or await blob.object_io(prefix + "signature.json") != encode({"hmac": sig.hex()}):
        return bad
    data = json.loads(raw)
    for j, (name, h) in enumerate(data["files"].items()):
        content = await blob.object_io(prefix + name)
        if hashlib.sha256(content).hexdigest() != h:
            return dict(verified=False, reason="file_mismatch", first_bad_index=j)
        if name == "ledger.ndjson.zst":
            result = verify_chain(
                [
                    json.loads(x)
                    for x in zstandard.ZstdDecompressor()
                    .decompress(content)
                    .splitlines()
                ]
            )
            if not result["verified"]:
                return result
            if result["root"] != data["root"]:
                return bad
    return dict(verified=True, checked_files=6)
