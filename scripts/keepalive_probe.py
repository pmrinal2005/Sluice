"""Production h11 liveness or one explicitly authorized 24-attempt calibration."""

import argparse
import json
import os
import time
import uuid
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def probe(base, live=False, token="", opener=None):
    parts = urlsplit(base)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username
        or parts.query
        or parts.fragment
    ):
        raise ValueError("HTTPS service URL required")
    opener = opener or build_opener(NoRedirect)

    def fetch(path, data=None):
        req = Request(
            base.rstrip("/") + path,
            data=data,
            headers={"Content-Type": "application/json"},
        )
        if token:
            req.add_unredirected_header("Authorization", "Bearer " + token)
        with opener.open(req, timeout=15) as response:
            if response.status != 200:
                raise RuntimeError("unexpected HTTP status")
            return json.load(response)

    if not live:
        if fetch("/healthz").get("ok") is not True:
            raise RuntimeError("not healthy")
        print("healthz OK")
        return
    if not token:
        raise ValueError("SLUICE_TOKEN required")
    run = uuid.UUID(fetch("/simulate/replay", b'{"n":24,"seed":42,"live":true}')["id"])
    deadline = time.monotonic() + 420
    while time.monotonic() < deadline:
        report = fetch(f"/simulate/runs/{run}/report")
        if report["done"]:
            print(
                json.dumps(
                    {
                        k: report.get(k)
                        for k in ("id", "t", "errors", "measured_ms", "calibrated")
                    }
                )
            )
            if (
                report.get("failed")
                or report["errors"]
                or report["t"] != 24
                or report["calibrated"] is not True
            ):
                raise RuntimeError("live calibration failed")
            return
        time.sleep(2)
    raise TimeoutError("calibration")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    probe(
        os.environ["SLUICE_URL"],
        parser.parse_args().live,
        os.getenv("SLUICE_TOKEN", ""),
    )
