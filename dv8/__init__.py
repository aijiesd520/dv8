"""dv8 — capture a real Chrome profile and emit a sandbox alignment patch."""

__version__ = "0.1.0"

from .capture import capture_profile
from .generate import generate_patch

__all__ = ["capture_profile", "generate_patch", "__version__"]
