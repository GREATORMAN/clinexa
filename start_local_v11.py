"""Start a separate local Clinexa V11 with Docker Desktop and Python 3."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.request import urlopen
import webbrowser

from seed_v11_demo import LOCAL, sign_in, add_demo_records

ROOT = Path(__file__).resolve().parent
NAME = "clinexa-v11-local"
VOLUME = "clinexa-v11-local-data"
IMAGE = "clinexa-v11:local"
EMAIL = "local.admin@example.com"

def docker(*args):
    subprocess.run(["docker", *args], cwd=ROOT, check=True)

def exists():
    return subprocess.run(["docker", "container", "inspect", NAME],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

def main():
    docker("info", "--format", "{{.ServerVersion}}")
    private = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ClinexaV11"
    private.mkdir(parents=True, exist_ok=True)
    envfile = private / "local.env"
    if not envfile.exists():
        password = secrets.token_urlsafe(24)
        fd = os.open(envfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join([
                "ENVIRONMENT=development",
                "DATABASE_URL=sqlite:////app/storage/local-demo.db",
                "STORAGE_PATH=/app/storage",
                "CORS_ORIGINS=http://127.0.0.1:8081,http://localhost:8081",
                "SECRET_KEY=" + secrets.token_urlsafe(48),
                "ENCRYPTION_KEY=" + secrets.token_urlsafe(48),
                "BOOTSTRAP_ADMIN_EMAIL=" + EMAIL,
                "BOOTSTRAP_ADMIN_PASSWORD=" + password,
                "BOOTSTRAP_ADMIN_NAME=Local Demo Administrator",
                "OLLAMA_BASE_URL=http://host.docker.internal:11434",
            ]) + "\n")
    values = dict(line.split("=", 1) for line in envfile.read_text().splitlines() if "=" in line)
    if exists():
        docker("start", NAME)
    else:
        docker("build", "-t", IMAGE, ".")
        docker("volume", "create", VOLUME)
        docker("run", "-d", "--name", NAME, "--env-file", str(envfile),
               "-p", "127.0.0.1:8081:8080", "-v", VOLUME + ":/app/storage", IMAGE)
    for _ in range(90):
        try:
            with urlopen(LOCAL + "/ready", timeout=2) as response:
                if response.status == 200:
                    break
        except OSError:
            time.sleep(2)
    else:
        docker("logs", "--tail", "60", NAME)
        raise RuntimeError("Local instance did not become ready. Review the logs above.")
    print("\nLocal site:", LOCAL)
    print("Administrator email:", EMAIL)
    print("Administrator password:", values["BOOTSTRAP_ADMIN_PASSWORD"])
    print("Credentials are saved privately at:", envfile)
    token = sign_in(LOCAL, EMAIL, values["BOOTSTRAP_ADMIN_PASSWORD"])
    add_demo_records(LOCAL, token)
    webbrowser.open(LOCAL)
    print("To stop: docker stop " + NAME)
    print("Your local database is stored in the named Docker volume " + VOLUME)

if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print("Startup failed:", exc, file=sys.stderr)
        sys.exit(1)
