import pkgutil

from textual import log, on
from textual.app import App, ComposeResult
from textual.containers import HorizontalGroup
from textual.events import Key
from textual.reactive import reactive
from textual.widgets import Footer, Input

from db import dml_query
from dialogs import Bevestigingsdialoog
from log_screens import BewerkLogItems
from messages import Filter
from models import Software
from software_screens import (
    BewerkSoftwareDetails,
    SoftwareItem,
    Softwarelijst,
    ToonSoftwareDetails,
)


class FilterPanel(HorizontalGroup):
    def compose(self) -> ComposeResult:
        yield Input(placeholder='Zoek', id='zoek-veld')


class NswiApp(App):
    try:
        CSS = pkgutil.get_data(__name__, 'main.tcss').decode(
            'utf-8'
        )  # nodig voor zipapp
    except Exception:
        CSS_PATH = 'main.tcss'  # voor development

    BINDINGS = [
        ('ctrl+f', 'toggle_filter', 'Toon of verberg Filter'),
        ('enter,space,f3', 'toon_details', 'Toon software details'),
        ('ctrl+e,f4', 'bewerk_details', 'Bewerk software details'),
        ('ctrl+n,shift+f4', 'nieuwe_software', 'Nieuwe software registratie'),
        ('ctrl+d,f8,delete', 'verwijder_software', 'Verwijder software registratie'),
        ('ctrl+l', 'bewerk_log', 'Bewerk log'),
        ('/', 'toon_filter', 'Toon en focus Filter'),
    ]

    toon_filter = reactive(False)
    software_lijst = reactive(dict[str, Software])

    def action_toon_details(self) -> None:
        if isinstance(self.focused, SoftwareItem):
            log('NswiApp details tonen van:', self.focused.data)
            self.push_screen(ToonSoftwareDetails(self.focused.data.id))

    def action_bewerk_details(self) -> None:
        if isinstance(self.focused, SoftwareItem):
            log('NswiApp details bewerken van:', self.focused.data)
            self.push_screen(BewerkSoftwareDetails(self.focused.data.id))

    def action_nieuwe_software(self) -> None:
        if isinstance(self.focused, SoftwareItem):
            log('NswiApp nieuwe software registratie ')
            self.push_screen(BewerkSoftwareDetails(None, True))

    def action_verwijder_software(self) -> None:
        def echt_verwijderen(ja: bool | None) -> None:
            if ja:
                log(f'verwijdering {oms} bevestigd')
                dml_query('verwijder_software', id=self.focused.data.id)  # type: ignore
                self.app.notify(f'registratie van {oms} verwijderd')
                self.app.reload()

        if isinstance(self.focused, SoftwareItem):
            if len(self.focused.siblings) < 1:
                self.app.notify(
                    """er moet tenminste 1 registratie blijven bestaan, \nverander evt. de inhoud van deze laatste registratie"""
                )
                return

            oms = f'{self.focused.data.naam} ({self.focused.data.id})'
            log(f'NswiApp verwijder software registratie {oms}')
            self.app.push_screen(
                Bevestigingsdialoog(f'Verwijder registratie van {oms}'),
                echt_verwijderen,
            )

    def action_bewerk_log(self) -> None:
        log(f'NswiApp - action_bewerk_log {self.focused.data.id}')  # type: ignore
        # self.app.notify(f'software log bewerken van: {self.focused.data.naam}')  # type: ignore
        self.push_screen(BewerkLogItems(self.focused.data, id='bewerklogitems'))  # type: ignore

    def action_toon_filter(self) -> None:
        self.toon_filter = True
        if self.toon_filter:
            self.query_one('#zoek-veld').focus()

    def action_toggle_filter(self) -> None:
        self.toon_filter = not self.toon_filter
        if self.toon_filter:
            self.query_one('#zoek-veld').focus()
        else:
            if self.grid.children:
                self.grid.children[0].focus()

    def watch_toon_filter(self, toon_filter: bool) -> None:
        log('\n -- NswiApp - watch_toon_filter', toon_filter)
        self.query_one(FilterPanel).set_class(toon_filter, '-visible')

    def compose(self) -> ComposeResult:
        log('\n -- NswiApp - compose')

        yield FilterPanel()
        self.grid = Softwarelijst()
        yield self.grid
        yield Footer()

    def on_load(self):
        log('\n -- NswiApp - on_load')

    def on_mount(self):
        log('\n -- NswiApp - on_mount')

    def on_ready(self):
        log('\n -- NswiApp - on_ready')
        log(self.tree)
        if self.grid.children:
            self.grid.children[0].focus()

    def reload(self):
        self.grid.post_message(Filter(''))

    @on(Input.Submitted, '#zoek-veld')
    def on_filter_submit(self, event: Input.Changed) -> None:
        log('\n -- NswiApp - on_filter_submit', event.value)
        self.grid.post_message(Filter(event.value))

    def on_focus_first_widget(self):
        log('\n -- NswiApp - on_focus_first_widget')
        if self.grid.children:
            self.grid.children[0].focus()

    def on_key(self, event: Key) -> None:

        log(f'. . . . NswiApp toetsaanslag: {event.key}, op screen: {self.screen.id}')
        if self.screen.id != '_default':
            # voorkom dat toetsaanslagen worden verwerkt als het command palette
            # of andere dialoog actief is
            # dat zou tot fouten leiden
            return

        if self.focused and self.focused.id != 'zoek-veld':
            if event.key == 'home':
                self.verander_focus('eerste')
            if event.key == 'right':
                self.verander_focus('volgende')
            elif event.key == 'down':
                self.verander_focus('volgende_rij')
            elif event.key in 'left':
                self.verander_focus('vorige')
            elif event.key in 'up':
                self.verander_focus('vorige_rij')
            elif event.key == 'end':
                self.verander_focus('laatste')
            elif event.key == '/':
                self.toon_filter = True

    def verander_focus(self, doel: str) -> None:
        if len(self.grid.children) < 1:
            return

        if doel == 'eerste':
            self.grid.children[0].focus()
        elif doel == 'volgende':
            self.screen.focus_next()
        elif doel == 'volgende_rij':
            p = self.grid.children.index(self.focused)
            c = self.grid.styles.grid_size_columns
            n = len(self.grid.children)
            verder = min(n - p - 1, c)  # niet verder dan de laatste
            for _ in range(verder):
                self.screen.focus_next(SoftwareItem)
        elif doel == 'vorige':
            self.screen.focus_previous(SoftwareItem)
        elif doel == 'vorige_rij':
            p = self.grid.children.index(self.focused)
            c = self.grid.styles.grid_size_columns
            terug = max(0, min(p, c))  # niet verder terug dan de eerste
            for _ in range(terug):
                self.screen.focus_previous()
        if doel == 'laatste':
            self.grid.children[-1].focus()
