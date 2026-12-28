"""JCL submission through the Hercules ASCII socket card reader (device 00C)."""
import socket

from . import config


def card_images(jcl: str) -> bytes:
    """Validate 80-column ASCII cards and return the deck as bytes."""
    lines = jcl.rstrip("\n").splitlines()
    for n, line in enumerate(lines, 1):
        if len(line) > 80:
            raise ValueError(f"card {n} exceeds 80 columns: {line[:20]}...")
        if not line.isascii():
            raise ValueError(f"card {n} has non-ASCII characters")
    return ("\n".join(lines) + "\n").encode("ascii")


def submit(jcl: str, timeout: float = 10) -> None:
    with socket.create_connection((config.HOST, config.READER_PORT), timeout=timeout) as s:
        s.sendall(card_images(jcl))
