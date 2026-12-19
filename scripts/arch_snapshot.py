import json
import sys
from pathlib import Path

if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.store.registry import graph

p = Path("architecture.lock.json")
s = graph()
assert (len(s["nodes"]), len(s["edges"])) == (17, 22)
if "--write" in sys.argv:
    p.write_text(json.dumps(s, indent=2) + "\n")
assert json.loads(p.read_text()) == s
if "--live" in sys.argv:
    from urllib.request import urlopen

    assert (
        json.load(urlopen(sys.argv[-1] + "/.well-known/architecture.json", timeout=5))
        == s
    )
print("arch:conformance", s["arch_hash"])
