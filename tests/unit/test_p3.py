import io
import json
import uuid
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts.keepalive_probe import probe


def test_openapi_snapshot(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json() == json.loads(Path("tests/golden/openapi.json").read_text())


def test_probe():
    def response(**body):
        f = io.BytesIO(json.dumps(body).encode())
        f.status = 200
        return f

    host = "https://example.invalid"
    api = Mock()
    api.open.return_value = response(ok=True)
    probe(host, opener=api)
    assert api.open.call_args.args[0].full_url == host + "/healthz"
    with pytest.raises(ValueError):
        probe("http://example.invalid", True, "test", api)
    for calibrated in (True, False):
        api.reset_mock()
        run = str(uuid.uuid4())
        api.open.side_effect = [
            response(id=run),
            response(done=True, t=24, errors=0, calibrated=calibrated),
        ]
        if calibrated:
            probe(host, True, "test", api)
        else:
            with pytest.raises(RuntimeError):
                probe(host, True, "test", api)
        post, get = [x.args[0] for x in api.open.call_args_list]
        assert post.full_url == host + "/simulate/replay"
        assert json.loads(post.data) == dict(n=24, live=True, seed=42)
        assert (
            get.data is None
            and get.full_url == host + "/simulate/runs/" + run + "/report"
        )
