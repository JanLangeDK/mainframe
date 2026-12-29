"""Passwords from the macOS login Keychain: generic password, service mainframe-lab-tso, account = MVS user."""
import subprocess

SERVICE = "mainframe-lab-tso"


def password(user: str) -> str | None:
    r = subprocess.run(["security", "find-generic-password", "-s", SERVICE, "-a", user, "-w"],
                       capture_output=True, text=True)
    return r.stdout.strip() or None
