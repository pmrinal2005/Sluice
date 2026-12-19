import subprocess
import sys
import time
import urllib.request

for _ in range(2):
    t = time.monotonic()
    p = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "api.main:app",
            "--port",
            "8765",
            "--loop",
            "asyncio",
            "--http",
            "h11",
            "--no-access-log",
        ]
    )
    try:
        for path, limit in [("healthz", 2), ("readyz", 5)]:
            while time.monotonic() - t < limit:
                try:
                    with urllib.request.urlopen(
                        "http://127.0.0.1:8765/" + path, timeout=0.2
                    ) as r:
                        print(path, r.status, time.monotonic() - t)
                        break
                except OSError:
                    time.sleep(0.02)
            else:
                raise TimeoutError(path)
    finally:
        s = time.monotonic()
        p.terminate()
        p.wait(5)
        print("drain", time.monotonic() - s)
