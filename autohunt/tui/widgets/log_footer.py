"""
LogFooter widget — real-time scrolling log panel at the bottom of the screen.
"""
from datetime import datetime
from textual.widgets import RichLog


class LogFooter(RichLog):
    """Scrollable log panel that auto-timestamps entries."""

    def log_msg(self, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.write(f"[dim]{ts}[/dim]  {message}")
