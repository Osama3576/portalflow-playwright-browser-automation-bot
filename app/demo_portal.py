from __future__ import annotations

from pathlib import Path


class DemoPortalServer:
    """Provide a stable file URL for the built-in demo portal page."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir

    def start(self) -> str:
        """Return the file URI for the static demo portal page."""
        portal_path = self.base_dir / 'demo_portal' / 'portal.html'
        return portal_path.resolve().as_uri()

    def stop(self) -> None:
        """Nothing to stop for the static demo portal."""
        return
