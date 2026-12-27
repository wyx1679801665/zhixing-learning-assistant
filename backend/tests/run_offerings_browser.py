"""Run from backend. Build in a temp folder, with an isolated DB and an ephemeral localhost port."""

import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


def main():
    backend = Path(__file__).resolve().parents[1]
    frontend = backend.parent / "frontend"
    os.chdir(backend)
    sys.path.insert(0, str(backend))
    with tempfile.TemporaryDirectory(prefix="zhixing-offerings-") as tmp:
        os.environ["ZHIXING_DATA"] = tmp
        from app.cli import migrate
        from app.core.db import engine, insert, now, transaction
        from app.core.security import password
        from app.main import app

        guide = "--admin" in sys.argv or "--guide" in sys.argv or "--editor" in sys.argv
        migrate()
        with transaction() as db:
            for role in ("student", "teacher", "admin"):
                insert(
                    db,
                    "users",
                    id=role,
                    name=role,
                    username=role,
                    role=role,
                    created_at=now(),
                    password_hash=password("TestPassword123!"),
                    must_change=0,
                )
            if "--manage" in sys.argv:
                insert(db, "users", id="admin2", name="管理同事", username="admin2",
                       role="admin", created_at=now(), password_hash=password("TestPassword123!"),
                       must_change=0)
            insert(db, "budgets", user_id="student")
        if guide:
            from offering_guide_fixture import seed_content

            seed_content("project-python-foundations")
        dist = Path(tmp) / "web"
        subprocess.run(
            ["node", "node_modules/vite/bin/vite.js", "build", "--outDir", str(dist)],
            cwd=frontend,
            check=True,
        )
        site = FastAPI()
        site.mount("/assets", StaticFiles(directory=dist / "assets"))
        from fastapi.responses import FileResponse

        @site.get("/")
        def index():
            return FileResponse(dist / "index.html")

        site.mount("/", app)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            url = "http://127.0.0.1:" + str(sock.getsockname()[1])
            server = uvicorn.Server(uvicorn.Config(site, log_level="warning", lifespan="off"))
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            thread.start()
            try:
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(0.05)
                subprocess.run(
                    [
                        "node",
                        "tests/school-management.mjs" if "--manage" in sys.argv else "tests/admin-editor.mjs" if "--admin" in sys.argv else "tests/teacher-editor.mjs" if "--editor" in sys.argv else "tests/school-library.mjs" if "--school" in sys.argv else "tests/course-video.mjs"
                        if "--video" in sys.argv
                        else "tests/offering-guide.mjs"
                        if guide
                        else "tests/offerings-browser.mjs",
                        url,
                    ],
                    cwd=frontend,
                    check=True,
                    timeout=120,
                )
            finally:
                server.should_exit = True
                thread.join(5)
                engine.dispose()


if __name__ == "__main__":
    main()
