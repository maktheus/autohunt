"""
MainScreen — 3-panel layout: sidebar | job list | job detail + log footer.
"""
import httpx
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Label, Log, RichLog

from autohunt.tui.widgets.job_detail import JobDetail
from autohunt.tui.widgets.job_list import JobList
from autohunt.tui.widgets.log_footer import LogFooter
from autohunt.tui.screens.prefill_editor import PrefillEditorScreen

API = "http://localhost:8000/api/v1"


class MainScreen(Screen):
    """Main 3-panel dashboard."""

    BINDINGS = [
        Binding("s", "scrape_now", "Scrape Now"),
        Binding("r", "refresh_jobs", "Refresh"),
        Binding("q", "quit_app", "Quit"),
    ]

    CSS = """
    MainScreen {
        layout: vertical;
    }

    #header-bar {
        height: 3;
        background: $primary;
        color: $text;
        content-align: center middle;
        text-style: bold;
    }

    #body {
        layout: horizontal;
        height: 1fr;
    }

    #sidebar {
        width: 20;
        background: $surface;
        border-right: solid $primary;
        padding: 1;
    }

    #sidebar Label {
        color: $text-muted;
        text-style: bold;
        margin-bottom: 1;
    }

    #center-panel {
        width: 1fr;
        border-right: solid $primary;
    }

    #detail-panel {
        width: 2fr;
    }

    #log-bar {
        height: 5;
        border-top: solid $primary;
        background: $surface-darken-2;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="body"):
            with Vertical(id="sidebar"):
                yield Label("▼ NAVEGAÇÃO")
                yield Label("● Novas", id="filter-new")
                yield Label("  Revisadas", id="filter-reviewed")
                yield Label("  Aplicadas", id="filter-applied")
                yield Label("  Rejeitadas", id="filter-rejected")
                yield Label("")
                yield Label("▼ FONTES")
                yield Label("  [x] Gupy", id="src-gupy")
                yield Label("  [x] LinkedIn", id="src-linkedin")
                yield Label("")
                yield Label("▼ AÇÕES")
                yield Label("  [S] Scrape Now")
                yield Label("  [R] Refresh")
                yield Label("  [Q] Quit")
            with Container(id="center-panel"):
                yield JobList(id="job-list")
            with Container(id="detail-panel"):
                yield JobDetail(id="job-detail")
        yield LogFooter(id="log-bar")
        yield Footer()

    def on_mount(self) -> None:
        self.load_jobs()

    @work(thread=True)
    def load_jobs(self, status: str = "new") -> None:
        try:
            resp = httpx.get(f"{API}/jobs", params={"status": status, "limit": 50}, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            self.app.call_from_thread(self.query_one("#job-list", JobList).populate, data["items"])
            self.app.call_from_thread(
                self.query_one("#log-bar", LogFooter).log_msg,
                f"Carregadas {data['total']} vagas (status={status})"
            )
        except Exception as e:
            self.app.call_from_thread(
                self.query_one("#log-bar", LogFooter).log_msg,
                f"[ERRO] Falha ao carregar vagas: {e}"
            )

    def on_job_list_job_selected(self, message) -> None:
        """Triggered when user selects a job in the list."""
        self.load_job_detail(message.job_id)

    @work(thread=True)
    def load_job_detail(self, job_id: str) -> None:
        try:
            resp = httpx.get(f"{API}/jobs/{job_id}", timeout=10)
            resp.raise_for_status()
            job = resp.json()
            self.app.call_from_thread(self.query_one("#job-detail", JobDetail).show_job, job)
        except Exception as e:
            self.app.call_from_thread(
                self.query_one("#log-bar", LogFooter).log_msg,
                f"[ERRO] Falha ao carregar detalhe: {e}"
            )

    def action_scrape_now(self) -> None:
        self.trigger_scrape()

    @work(thread=True)
    def trigger_scrape(self) -> None:
        try:
            resp = httpx.post(
                f"{API}/scraper/trigger",
                json={"source": "gupy", "keyword": "python backend"},
                timeout=10,
            )
            self.app.call_from_thread(
                self.query_one("#log-bar", LogFooter).log_msg,
                f"Scrape disparado: {resp.json()}"
            )
        except Exception as e:
            self.app.call_from_thread(
                self.query_one("#log-bar", LogFooter).log_msg,
                f"[ERRO] Scrape falhou: {e}"
            )

    def action_refresh_jobs(self) -> None:
        self.load_jobs()

    def action_quit_app(self) -> None:
        self.app.exit()

    # --- Handle apply/reject from JobDetail panel ---

    def on_job_detail_apply_requested(self, message: JobDetail.ApplyRequested) -> None:
        self._create_prefill(message.job_id)

    def on_job_detail_reject_requested(self, message: JobDetail.RejectRequested) -> None:
        self._reject_job(message.job_id)

    @work(thread=True)
    def _create_prefill(self, job_id: str) -> None:
        log = self.query_one("#log-bar", LogFooter)
        self.app.call_from_thread(log.log_msg, f"Gerando rascunho para {job_id}…")
        try:
            resp = httpx.post(f"{API}/jobs/{job_id}/prefill", timeout=60)
            if resp.status_code == 409:
                # Draft exists — fetch it
                draft_id = resp.json().get("draft_id")
                resp2 = httpx.get(f"{API}/prefill/{draft_id}", timeout=10)
                draft = resp2.json()
            else:
                resp.raise_for_status()
                draft = resp.json()
            self.app.call_from_thread(self.app.push_screen, PrefillEditorScreen(draft))
        except Exception as e:
            self.app.call_from_thread(log.log_msg, f"[ERRO] Prefill falhou: {e}")

    @work(thread=True)
    def _reject_job(self, job_id: str) -> None:
        log = self.query_one("#log-bar", LogFooter)
        try:
            httpx.patch(f"{API}/jobs/{job_id}/status", json={"status": "rejected"}, timeout=10)
            self.app.call_from_thread(log.log_msg, f"Vaga {job_id} rejeitada.")
            self.app.call_from_thread(self.load_jobs)
        except Exception as e:
            self.app.call_from_thread(log.log_msg, f"[ERRO] Rejeição falhou: {e}")
