"""
JobDetail widget — renders full job info + LLM analysis + action buttons.
Handles 'a' (apply/prefill) and 'r' (reject) key actions.
"""
import httpx
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import ScrollableContainer, VerticalScroll
from textual.widgets import Button, Label, Markdown, Static

API = "http://localhost:8000/api/v1"


class JobDetail(ScrollableContainer):
    """Right-panel showing job detail and LLM analysis."""

    BINDINGS = [
        Binding("a", "apply", "Aplicar"),
        Binding("r", "reject", "Rejeitar"),
    ]

    DEFAULT_CSS = """
    JobDetail {
        padding: 1 2;
        overflow-y: auto;
    }
    #job-title { text-style: bold; color: $accent; font-size: 1.2; }
    #job-meta { color: $text-muted; margin-bottom: 1; }
    #score-bar { margin: 1 0; }
    #analysis-block { background: $surface-darken-1; padding: 1; border: solid $primary; margin: 1 0; }
    #actions { layout: horizontal; height: 3; margin-top: 1; }
    #actions Button { margin-right: 1; }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._current_job: dict | None = None

    def compose(self) -> ComposeResult:
        yield Label("Selecione uma vaga na lista →", id="job-title")
        yield Label("", id="job-meta")
        yield Static("", id="score-bar")
        yield Static("", id="analysis-block")
        yield Static("", id="description-block")
        with Static(id="actions"):
            yield Button("⚡ [a] Gerar Rascunho & Aplicar", id="btn-apply", variant="success")
            yield Button("✗ [r] Rejeitar", id="btn-reject", variant="error")

    def show_job(self, job: dict) -> None:
        self._current_job = job
        score = job.get("score") or 0
        score_bar = "█" * (score // 10) + "░" * (10 - score // 10)
        remote_label = "🌐 Remoto" if job.get("remote") else "🏢 Presencial"

        self.query_one("#job-title", Label).update(job.get("title", ""))
        self.query_one("#job-meta", Label).update(
            f"{job.get('company', '')}  |  {remote_label}  |  {job.get('source', '').upper()}"
        )

        score_color = "green" if score >= 70 else ("yellow" if score >= 40 else "red")
        self.query_one("#score-bar", Static).update(
            f"[{score_color}]Match: {score}%  {score_bar}[/{score_color}]"
        )

        pros = job.get("ai_pros") or []
        cons = job.get("ai_cons") or []
        keywords_missing = job.get("ai_keywords_missing") or []
        reasoning = job.get("ai_reasoning") or "Análise pendente…"

        analysis = f"[bold]🤖 Análise LLM[/bold]\n"
        analysis += f"[green]✓ Pontos fortes:[/green] {', '.join(pros) or '—'}\n"
        analysis += f"[yellow]⚠ Gaps:[/yellow] {', '.join(cons) or '—'}\n"
        analysis += f"[red]🔑 Keywords faltando:[/red] {', '.join(keywords_missing) or '—'}\n"
        analysis += f"\n{reasoning}"
        self.query_one("#analysis-block", Static).update(analysis)

        desc = job.get("description", "")[:1500]
        self.query_one("#description-block", Static).update(
            f"[dim]──── Descrição ────[/dim]\n{desc}"
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-apply":
            self.action_apply()
        elif event.button.id == "btn-reject":
            self.action_reject()

    def action_apply(self) -> None:
        if self._current_job:
            self.post_message(self.ApplyRequested(self._current_job["id"]))

    def action_reject(self) -> None:
        if self._current_job:
            self.post_message(self.RejectRequested(self._current_job["id"]))

    # --- Messages ---
    from textual.message import Message

    class ApplyRequested(Message):
        def __init__(self, job_id: str):
            super().__init__()
            self.job_id = job_id

    class RejectRequested(Message):
        def __init__(self, job_id: str):
            super().__init__()
            self.job_id = job_id
