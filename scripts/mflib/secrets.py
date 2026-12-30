"""Text that must not be in the repository: private keys, tokens, passwords in JCL or assignments, private mail addresses."""
import re

PATTERNS = {
    "private key": r"BEGIN [A-Z ]*PRIVATE KEY",
    "token": r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|AKIA[A-Z0-9]{16}|xox[abpr]-[A-Za-z0-9-]{10,})",
    "key assignment": r"(?i)\b\w*(?:api_?key|app_?key|user_?key|secret|passwd|password|token)[\"']?\s*[:=]\s*(?:[\"'][^\"'\s{}<>$]{4,}[\"']|[A-Za-z0-9+/_-]{16,})",
    "JCL password": r"(?:\bUSER=\w+,\S*?|//.*?[, ])\bPASSWORD=[^,\s.;`\"'\\{]+",
    "mail address": r"\b[A-Za-z0-9._%+-]+@(?!(?:[A-Za-z0-9-]+\.)*(?:example\.(?:com|org)|anthropic\.com|listserv\.ua\.edu)\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[a-z]{2,}\b",
}

INVENTED = re.compile(r"PASSWORD=(PW02|OTHER1|FAKE9PW|\*+)\b|PASSWORD=\*+")  # values made up for the unit tests


def find(text: str) -> list[str]:
    """Kind and place of every hit; never the text itself."""
    return [f"{kind} in line {text.count(chr(10), 0, m.start()) + 1}" for kind, pattern in PATTERNS.items() for m in re.finditer(pattern, text)
            if not INVENTED.search(m[0])]
