"""Passwords from the macOS login Keychain: generic password, service mainframe-lab-tso, account = MVS user."""
import re
import subprocess

SERVICE = "mainframe-lab-tso"
MASK = "********"
CARD = re.compile(r"(PASSWORD=)(\([^)\n]*\)|[^\s,)]+)", re.IGNORECASE)
_used: set[str] = set()  # passwords handed out by this process: they must not come back in evidence


def password(user: str) -> str | None:
    r = subprocess.run(["security", "find-generic-password", "-s", SERVICE, "-a", user, "-w"],
                       capture_output=True, text=True)
    found = r.stdout.strip() or None
    if found:
        _used.add(found)
    return found


def redact(text: str) -> str:
    """Mask job-card passwords and every password this process has used."""
    text = CARD.sub(rf"\g<1>{MASK}", text)
    for secret in _used:
        text = re.sub(rf"(?<![A-Z0-9@#$]){re.escape(secret)}(?![A-Z0-9@#$])", MASK, text, flags=re.IGNORECASE)
    return text
