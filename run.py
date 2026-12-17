from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
FRONTEND_DIST = FRONTEND_DIR / "dist"


def _find_npm() -> str | None:
    """Locate npm executable on Windows/POSIX including user-space Node.js."""
    for candidate in ("npm.cmd", "npm"):
        found = shutil.which(candidate)
        if found:
            return found
    local_npm = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "nodejs" / "npm.cmd"
    if local_npm.is_file():
        return str(local_npm)
    return None


def ensure_frontend_built(force_build: bool = False) -> None:
    """Build the React frontend bundle if dist/ is missing or rebuild is requested."""
    if (FRONTEND_DIST / "index.html").is_file() and not force_build:
        return

    npm = _find_npm()
    if not npm:
        raise RuntimeError(
            "Node.js/npm not found, and frontend/dist is missing. Install Node.js LTS to build the UI."
        )

    if not (FRONTEND_DIR / "node_modules").exists():
        print("Installing frontend dependencies...")
        subprocess.run([npm, "install"], cwd=str(FRONTEND_DIR), check=True)

    print("Building React frontend bundle...")
    subprocess.run([npm, "run", "build"], cwd=str(FRONTEND_DIR), check=True)


def main() -> None:
    """Run the entire EduPredict AI application on one endpoint (http://127.0.0.1:8000)."""
    force_build = "--build" in sys.argv
    ensure_frontend_built(force_build=force_build)

    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))

    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

    import uvicorn

    print(f"Starting EduPredict AI (Frontend + Backend + SQLite) on http://{host}:{port}")
    uvicorn.run("app.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
