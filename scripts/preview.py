"""Start the same h11 service as Docker, scoped to the Next preview parent."""

import os
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    python = os.getenv("SLUICE_PYTHON")
    if not python and Path(".venv/bin/python").exists():
        python = ".venv/bin/python"
    if not python:
        env = Path("/tmp/sluice-preview-env")
        uv = shutil.which("uv")
        if not uv:
            target = Path("/tmp/sluice-preview-bootstrap")
            uv = str(target / "bin" / "uv")
            if not Path(uv).exists():
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pip",
                        "install",
                        "--no-input",
                        "--target",
                        str(target),
                        "uv==0.14.0",
                    ],
                    check=True,
                )
        os.environ["UV_PROJECT_ENVIRONMENT"] = str(env)
        subprocess.run(
            [uv, "sync", "--python", "3.12", "--frozen", "--no-install-project"],
            check=True,
        )
        python = str(env / "bin" / "python")
    os.execv(
        python,
        [
            python,
            "-m",
            "uvicorn",
            "api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "18674",
            "--loop",
            "asyncio",
            "--http",
            "h11",
            "--workers",
            "1",
            "--no-access-log",
            "--timeout-graceful-shutdown",
            "4",
        ],
    )


if __name__ == "__main__":
    main()
