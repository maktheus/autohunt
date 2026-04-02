"""
AutoHunt Textual TUI — Main Application
"""
from textual.app import App, ComposeResult
from textual.binding import Binding
from autohunt.tui.screens.main import MainScreen


class AutoHuntApp(App):
    """AutoHunt Terminal UI."""

    CSS = """
    Screen {
        background: $surface;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
    ]

    def on_mount(self) -> None:
        self.push_screen(MainScreen())


def run():
    app = AutoHuntApp()
    app.run()


if __name__ == "__main__":
    run()
