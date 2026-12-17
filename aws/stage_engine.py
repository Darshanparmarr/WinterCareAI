"""Stage the WinterCare AI engine as the source of the Lambda function.

The Lambda runs the same engine code as the FastAPI backend (backend/app/ai). Rather than
point SAM at the whole backend (web framework, database layer, local .env and SQLite file),
this copies only the engine's own modules into aws/.build/engine, the CodeUri of both
functions, and then checks that the staged package imports with the Python standard library
alone. The nightly cold-wave watch's handler (aws/watch_handler.py) goes in at the top level.

Usage (from the repository root):  python aws/stage_engine.py
Then:                              cd aws && sam build
"""

import shutil
import subprocess
import sys
from pathlib import Path

AWS_DIR = Path(__file__).resolve().parent
ROOT = AWS_DIR.parent
SOURCE = ROOT / "backend"
DEFAULT_OUT = AWS_DIR / ".build" / "engine"

# Everything the engine imports. Anything else is a mistake: the import check below fails.
FILES = [
    "app/__init__.py",
    "app/core/__init__.py",
    "app/core/enums.py",
    "app/core/locations.py",
    *(str(path.relative_to(SOURCE).as_posix()) for path in sorted((SOURCE / "app" / "ai").glob("*.py"))),
]
# Handlers that live in aws/, staged at the package's top level.
HANDLERS = ["watch_handler.py"]

IMPORT_CHECK = (
    "import sys; sys.path.insert(0, sys.argv[1]); "
    "import app.ai.lambda_handler as h; import watch_handler; "
    "print(h.handler({'rawPath': '/health', 'requestContext': {'http': {'method': 'GET'}}})['body'])"
)


def stage(out: Path = DEFAULT_OUT) -> list[str]:
    out = out.resolve()
    if out.exists():
        shutil.rmtree(out)
    for relative in FILES:
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / relative, target)
    for name in HANDLERS:
        shutil.copy2(AWS_DIR / name, out / name)

    # -I: ignore environment variables and user site; -S: no site-packages at all. If the
    # engine ever imports a third-party package (SQLAlchemy, FastAPI, ...), this fails.
    # -B: leave no __pycache__ behind in the package.
    check = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-c", IMPORT_CHECK, str(out)], capture_output=True, text=True, check=False
    )
    if check.returncode != 0:
        raise SystemExit(f"Staged engine does not import with the standard library alone:\n{check.stderr}")
    return [*FILES, *HANDLERS]


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    files = stage(out)
    size = sum((out / f).stat().st_size for f in files)
    print(f"Staged {len(files)} files ({size / 1024:.0f} KB) into {out}")
    print("Standard-library import check passed. Next: cd aws && sam build")
    return 0


if __name__ == "__main__":
    sys.exit(main())
