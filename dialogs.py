from textual.app import ComposeResult
from textual.containers import HorizontalGroup, VerticalGroup
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class Bevestigingsdialoog(ModalScreen[bool]):
    """Een herbruikbare bevestigingsdialoog."""

    BINDINGS = [('up,down,left,right', 'andere_button', 'Focus andere knop')]

    def __init__(self, vraag: str, ja_label: str = 'Ja', nee_label='Nee'):
        super().__init__()
        self.vraag = vraag
        self.ja_label = ja_label
        self.nee_label = nee_label

    def action_andere_button(self):
        self.focus_next('Button')

    def compose(self) -> ComposeResult:
        with VerticalGroup(id='bevestiging'):
            yield Label(self.vraag, id='vraag')
            with HorizontalGroup(id='knoppen'):
                yield Button(self.ja_label, flat=True, id='ja', classes='invoerknop')
                yield Button(self.nee_label, flat=True, id='nee', classes='invoerknop')

    def on_mount(self):
        self.focus_next('#nee')

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == 'ja':
            self.dismiss(True)
        else:
            self.dismiss(False)
