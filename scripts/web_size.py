import gzip
from pathlib import Path

base = Path("web/dist")
assert (base / "index.html").is_file() and list(base.rglob("*.js"))
size = sum(
    len(gzip.compress(f.read_bytes(), mtime=0)) for f in base.rglob("*") if f.is_file()
)
print("web/dist gzip bytes", size)
assert size <= 250000
