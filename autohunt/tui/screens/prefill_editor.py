"""
PrefillEditorScreen — full-screen editor for the prefill draft before confirmation.
Allows editing: CV text, cover letter, and individual form fields.
"""
import json
import httpx
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, TextArea, Input, Static

API = "http://localhost:8000/api/v1"


class PrefillEditorScreen(Screen):
    """
    Displayed when user presses 'a' on a job.
    Shows 3 editable panels: CV, Cover Letter, Form Fields.
    User confirms → calls /prefill/{id}/confirm.
    """

    BINDINGS = [
        Binding("ctrl+s", "save_and_confirm", "Salvar & Confirmar"),
        Binding("escape", "cancel", "Cancelar"),
    ]

    CSS = """
    PrefillEditorScreen { layout: vertical; }
    #editor-body { layout: horizontal; height: 1fr; }
    #cv-panel, #cover-panel, #fields-panel {
        width: 1fr; border: solid $primary; padding: 1; margin: 1;
    }
    #panel-title { text-style: bold; color: $accent; margin-bottom: 1; }
    #action-bar { height: 5; layout: horizontal; align: center middle; }
    #action-bar Button { margin: 0 1; }
    #status-label { color: $text-muted; }
    TextArea { height: 1fr; }
    """

    def __init__(self, draft: dict, **kwargs):
        super().__init__(**kwargs)
        self._draft = draft
        self._draft_id = draft["id"]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Label(
            f"📝 Revisão Pré-Candidatura — {self._draft.get('portal_detected', '').upper()}  "
            f"(expira: {self._draft.get('expires_at', '?')[:16]})",
            id="status-label"
        )

        # Warnings
        warnings = self._draft.get("warnings", [])
        if warnings:
            warn_text = "  ⚠  " + "  |  ".join(warnings)
            yield Label(f"[yellow]{warn_text}[/yellow]", markup=True)

        with Horizontal(id="editor-body"):
            with Vertical(id="cv-panel"):
                yield Label("📄 CV Adaptado", id="panel-title")
                yield TextArea(self._draft.get("cv_text", ""), id="cv-editor", language="markdown")

            with Vertical(id="cover-panel"):
                yield Label("✉️  Carta de Apresentação", id="panel-title")
                yield TextArea(self._draft.get("cover_letter", ""), id="cover-editor")

            with Vertical(id="fields-panel"):
                yield Label("📋 Campos do Formulário", id="panel-title")
                yield ScrollableContainer(id="fields-container")

        with Horizontal(id="action-bar"):
            yield Button("✅ Confirmar & Abrir Browser [Ctrl+S]", id="btn-confirm", variant="success")
            yield Button("❌ Cancelar [Esc]", id="btn-cancel", variant="error")

        yield Footer()

    def on_mount(self) -> None:
        container = self.query_one("#fields-container")
        fields = self._draft.get("form_fields", {})
        for key, value in fields.items():
            container.mount(Label(f"[dim]{key}[/dim]", markup=True))
            container.mount(Input(value=str(value), id=f"field-{key}", placeholder=key))

    def _collect_edits(self) -> dict:
        cv_text = self.query_one("#cv-editor", TextArea).text
        cover = self.query_one("#cover-editor", TextArea).text
        fields = {}
        for key in self._draft.get("form_fields", {}):
            try:
                inp = self.query_one(f"#field-{key}", Input)
                fields[key] = inp.value
            except Exception:
                pass
        return {"cv_text": cv_text, "cover_letter": cover, "form_fields": fields}

    def action_save_and_confirm(self) -> None:
        self._do_confirm()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-confirm":
            self._do_confirm()
        elif event.button.id == "btn-cancel":
            self.action_cancel()

    @work(thread=True)
    def _do_confirm(self) -> None:
        edits = self._collect_edits()
        try:
            # 1. Save edits
            httpx.patch(f"{API}/prefill/{self._draft_id}", json=edits, timeout=30)
            # 2. Confirm
            resp = httpx.post(f"{API}/prefill/{self._draft_id}/confirm", timeout=120)
            resp.raise_for_status()
            result = resp.json()
            self.app.call_from_thread(
                self.app.notify,
                f"✅ Candidatura registrada! PDF: {result.get('cv_pdf_path')}"
            )
            self.app.call_from_thread(self.app.pop_screen)
        except httpx.HTTPStatusError as e:
            detail = e.response.json().get("detail", str(e))
            self.app.call_from_thread(self.app.notify, f"[ERRO] {detail}", severity="error")
        except Exception as e:
            self.app.call_from_thread(self.app.notify, f"[ERRO] {e}", severity="error")

    def action_cancel(self) -> None:
        self.app.pop_screen()
