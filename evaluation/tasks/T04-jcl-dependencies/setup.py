"""Starting state: the application without its specification, analyses, modern code and tests (an inherited system)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import DERIVED, remove  # noqa: E402

remove(*DERIVED)
