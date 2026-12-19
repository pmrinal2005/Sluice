import os
import sys
from urllib.request import Request, urlopen

base = os.environ["SLUICE_URL"].rstrip("/")
if not base.startswith("https://"):
    raise ValueError("HTTPS required")
if "--live" in sys.argv:
    for _ in range(24):
        r = Request(
            base + "/v1/complete",
            data=b'{"prompt":"What is two plus two?","max_tokens":8}',
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + os.environ["SLUICE_TOKEN"],
            },
        )
        with urlopen(r, timeout=15) as response:
            assert response.status == 200
else:
    with urlopen(base + "/api/health", timeout=10) as response:
        assert response.status == 200
