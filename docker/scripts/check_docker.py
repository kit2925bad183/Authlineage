"""Check Docker availability and daemon connectivity."""
import json
import shutil
import subprocess
import sys


def check_docker_status():
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return {
            "docker_available": False,
            "cli_installed": False,
            "daemon_running": False,
            "cli_version": None,
            "error": "Docker CLI not found in PATH",
        }

    # Get CLI version
    try:
        ver_proc = subprocess.run([docker_bin, "--version"], capture_output=True, text=True, timeout=5)
        cli_version = ver_proc.stdout.strip()
    except Exception as exc:
        cli_version = str(exc)

    # Test daemon ping
    try:
        ping_proc = subprocess.run([docker_bin, "info"], capture_output=True, text=True, timeout=5)
        daemon_ok = (ping_proc.returncode == 0)
        err = ping_proc.stderr.strip() if not daemon_ok else None
    except Exception as exc:
        daemon_ok = False
        err = str(exc)

    return {
        "docker_available": daemon_ok,
        "cli_installed": True,
        "daemon_running": daemon_ok,
        "cli_version": cli_version,
        "error": err,
    }


if __name__ == "__main__":
    status = check_docker_status()
    print(json.dumps(status, indent=2))
    sys.exit(0 if status["daemon_running"] else 1)

