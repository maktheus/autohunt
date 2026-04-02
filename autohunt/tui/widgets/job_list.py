"""
JobList widget — scrollable list of jobs with score badge.
Emits JobSelected message when user presses Enter.
"""
from textual.message import Message
from textual.widgets import ListItem, ListView, Label
from textual.app import ComposeResult


class JobList(ListView):
    """Scrollable job list that emits JobSelected on Enter."""

    class JobSelected(Message):
        def __init__(self, job_id: str) -> None:
            super().__init__()
            self.job_id = job_id

    def populate(self, jobs: list[dict]) -> None:
        self.clear()
        if not jobs:
            self.append(ListItem(Label("  Nenhuma vaga encontrada.")))
            return
        for job in jobs:
            score = job.get("score") or 0
            remote_icon = "🌐" if job.get("remote") else "🏢"
            score_color = "green" if score >= 70 else ("yellow" if score >= 40 else "red")
            label_text = (
                f"[bold]{job['title']}[/bold]\n"
                f"  {remote_icon} {job['company']} | "
                f"[{score_color}]●{score}%[/{score_color}] | "
                f"{job.get('source', '').upper()}"
            )
            item = ListItem(Label(label_text, markup=True), id=f"job-{job['id']}")
            item._job_id = job["id"]  # store for selection
            self.append(item)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        job_id = getattr(item, "_job_id", None)
        if job_id:
            self.post_message(self.JobSelected(job_id))
