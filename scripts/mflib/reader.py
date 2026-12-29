"""JCL submission through the Hercules socket card readers: ASCII (device 00C) and EBCDIC (device 10C)."""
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


BINARY = "{BINARY}"  # card that submit_binary replaces with the binary 80-byte cards


def binary_deck(jcl: str, data: bytes) -> bytes:
    """EBCDIC deck in which the BINARY card is replaced by `data` (whole 80-byte cards)."""
    if len(data) % 80:
        raise ValueError("binary data is not a whole number of 80-byte cards")
    before, after = ("".join(card.ljust(80) for card in part.splitlines()).encode("cp037")
                     for part in card_images(jcl).decode("ascii").split(BINARY + "\n"))
    return before + data + after


def submit_binary(jcl: str, data: bytes, timeout: float = 60) -> None:
    with socket.create_connection((config.HOST, config.EBCDIC_READER_PORT), timeout=timeout) as s:
        s.sendall(binary_deck(jcl, data))


def submit(jcl: str, timeout: float = 10) -> None:
    with socket.create_connection((config.HOST, config.READER_PORT), timeout=timeout) as s:
        s.sendall(card_images(jcl))
