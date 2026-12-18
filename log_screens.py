from datetime import date
from typing import cast

from textual import log
from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical, VerticalGroup
from textual.events import Key
from textual.screen import ModalScreen
from textual.validation import Function
from textual.widgets import Input, Static

from db import dml_query, naam_query, naam_query_1rij
from dialogs import Bevestigingsdialoog
from messages import FocusFirstWidget
from models import Software
from validators import LogDatumValidator, LogValidatieFout
from widgets import ToonMarkdown


class LogItem(Vertical):
    DEFAULT_CSS = """
    LogItem {
        height: auto;
        min-height: 8;
        border: $boost tall;
        padding: 1;
    }
    LogItem:focus-within {
        border: $secondary tall;
    }

    /* standaard: alleen de Markdown laten zien */
    LogItem Input { display: none; }
    LogItem Button { display: none; }

    /* item (of een kind) heeft focus: alleen de Inputs laten zien, de Markdown wordt dan verborgen */
    LogItem:focus-within Input { display: block; }
    LogItem:focus-within ToonMarkdown { display: none; }

    #datum {
        width: 17;
    }
    """

    can_focus = True

    def __init__(
        self,
        software: Software,
        datum: str = '',
        opmerking: str = '',
        nieuw: bool = False,
    ) -> None:
        super().__init__()
        self._sw = software
        if datum:
            self._datum = datum
        else:
            self._datum = date.today().isoformat()
        self._opmerking = opmerking
        self._nieuw = nieuw

        self._datum_init = self._datum
        self._opmerking_init = self._opmerking

    @property
    def software_id(self) -> int:
        return self._sw.id

    @property
    def nieuw(self) -> bool:
        return self._nieuw

    @property
    def datum(self) -> str:
        return self._datum

    @property
    def aangepast(self) -> bool:
        return any(
            [
                self._opmerking != self._opmerking_init,
                self._datum != self._datum_init,
            ]
        )

    @property
    def onveranderd(self) -> bool:
        return not self.aangepast

    def _as_markdown(self) -> str:
        return f'**{self._datum}**\n\n{self._opmerking}'

    def compose(self) -> ComposeResult:
        yield ToonMarkdown(self._as_markdown())
        yield Input(
            value=self._datum,
            id='datum',
            placeholder='jjjj-mm-dd',
            max_length=10,
            validators=[LogDatumValidator(self._sw)],
            validate_on=['blur', 'submitted'],
        )
        yield Input(
            self._opmerking,
            id='opmerking',
            placeholder='opmerking',
            validators=[
                Function(lambda opm: opm.strip() != '', 'geef een beschrijving')
            ],
        )

    def verwijder_uit_db(self):
        dml_query('verwijder_log_entry', id=self._sw.id, datum=self._datum_init)

    def verwerk_aanpassingen(self) -> None:

        def bewaar_aanpassingen(bevestiging: bool | None) -> None:
            if bevestiging:
                self.app.notify(f'aanpassing gedaan {self}')
                if self.nieuw:
                    dml_query(
                        'nieuwe_log_entry',
                        id=self._sw.id,
                        datum=self.datum,
                        opmerking=self._opmerking,
                    )
                else:
                    dml_query(
                        'wijzig_log_entry',
                        id=self._sw.id,
                        nieuwe_datum=self.datum,
                        opmerking=self._opmerking,
                        datum=self._datum_init,
                    )
            else:
                self._datum = self._datum_init
                self._opmerking = self._opmerking_init
                self.update_display()
                self.app.notify('aanpassing geannuleerd')

            self.focus()

        if not self.aangepast:
            return

        w_datum = cast(Input, self.query_one('#datum'))
        w_opmerking = cast(Input, self.query_one('#opmerking'))

        log('VALIDATE: ', w_datum.is_valid, w_opmerking.is_valid)
        if not all([w_datum.is_valid, w_opmerking.is_valid]):
            # return False, 'invoer bevat fouten'
            log('FOUT FOUT FOUT FOUT FOUT FOUT FOUT FOUT FOUT FOUT ')
            if w_datum.is_valid:
                melding_datum = ''
            else:
                melding_datum = 'gebruik een datum in formaat jjjj-mm-dd'
            if w_opmerking.is_valid:
                melding_opmerking = ''
            else:
                melding_opmerking = 'plaats een opmerking/omschrijving'

            raise LogValidatieFout(
                (
                    melding_datum + '\n' + melding_opmerking
                ).strip(),  # strip evt. overbodige lege regel
                veld=w_datum if w_opmerking.is_valid else w_opmerking,
            )

        if self.nieuw or self._datum != self._datum_init:
            rij = naam_query_1rij(
                'log_datum_controle', id=self._sw.id, datum=self.datum
            )

            if rij and rij.aantal > 0:
                raise LogValidatieFout(
                    f'{self.datum} wordt al gebruikt, kies een andere datum ', w_datum
                )

        self.app.push_screen(
            Bevestigingsdialoog('aanpassingen bewaren?'), bewaar_aanpassingen
        )

    def on_focus(self, event: events.Focus) -> None:
        log(f'LOGITEM-focus {self}', event.control)
        if self._nieuw and self._opmerking.strip() == '':
            # dit is een nieuw logitem zonder data => zet de focus op het opmerking-veld
            self.call_after_refresh(self.query_one('#opmerking', Input).focus)

    def on_blur(self, event: events.Blur) -> None:
        if self.aangepast and isinstance(self.app.focused, LogItem):
            try:
                self.verwerk_aanpassingen()
            except LogValidatieFout as fout:
                fout.veld.focus()
                self.app.notify(str(fout), severity='error')

    def on_input_submitted(self, event: Input.Changed) -> None:
        log('on_input_submit: ', event)
        if self.aangepast:
            try:
                self.verwerk_aanpassingen()
            except LogValidatieFout as fout:
                fout.veld.focus()
                self.app.notify(str(fout), severity='error')

    def on_input_changed(self, event: Input.Changed) -> None:
        log('LogItem input changed, value:', event.value)
        if event.input.id == 'datum':
            self._datum = event.value
        else:
            self._opmerking = event.value
        self.query_one(ToonMarkdown).update(self._as_markdown())

    def update_display(self):
        cast(Input, self.query_one('#datum')).value = self._datum
        cast(Input, self.query_one('#opmerking')).value = self._opmerking

    async def on_key(self, event: Key) -> None:
        log.info('----> LogItem.on_key:', self.app.focused, 'toets:', event.key)
        if event.key == 'escape':
            if self._nieuw and self._opmerking.strip() == '':
                log(
                    f'verwijder nieuwe log zonder data (screen: {self.screen}), siblings: ',
                    self.visible_siblings,
                )
                volgende = None
                for item in self.siblings:
                    if isinstance(item, LogItem) and not item.nieuw:
                        volgende = item
                        break
                await self.remove()  # wachten totdat item verwijderd is
                if volgende:
                    volgende.call_after_refresh(volgende.focus)
                    volgende.call_after_refresh(
                        lambda: volgende.parent.scroll_home(animate=False)  # type: ignore
                    )
                    self.app.notify('nieuw, niet-ingevuld logitem is verwijderd')
                else:
                    log('DE VERWIJDERDE NIEUWE WAS DE LAATSTE')
                    self.app.pop_screen()

            elif isinstance(self.app.focused, Input):
                # ga uit de 'edit mode' en toon het LogItem als markdown
                log('ga uit de edit-mode en toon het LogItem als markdown')
                event.stop()
                self.call_after_refresh(self.focus)
            else:
                # sluit de dialoog
                self.app.pop_screen()

        if isinstance(self.app.focused, LogItem):
            if event.key in ('f4', 'ctrl+e'):
                # zorg dat de inputs worden gerenderd ipv de markdown
                self.call_after_refresh(self.query_one('#datum', Input).focus)
            elif event.key == 'tab':
                # zorg dat de focus op het volgende LogItem komt i.p.v. een Input van het LogItem
                event.stop()
                self.app.screen.focus_next(LogItem)
            elif event.key == 'shift+tab':
                # zorg dat de focus op het vorige LogItem komt i.p.v. een Input van het LogItem
                event.stop()
                self.app.screen.focus_previous(LogItem)
                # self.app.screen.post_message(Key('up', None))
        elif isinstance(self.app.focused, Input):
            if event.key in ['tab', 'shift+tab']:
                # houdt de focus op de Inputs binnen het huidige LogItem
                self.app.focused.visible_siblings[0].focus()
                event.stop()

    def __str__(self) -> str:
        return f'LogItem {"(nieuw)" if self.nieuw else ""}: {self._datum} - {self._opmerking}'


class BewerkLogItems(ModalScreen):
    def __init__(self, software: Software, id=id, nieuw=False):
        super().__init__(id=id)
        self._sw = software
        self._logdata: list[tuple] = []
        for rij in naam_query('log_entries', id=self._sw.id):
            self._logdata.append(rij)

    def compose(self) -> ComposeResult:
        with VerticalGroup(id='logitems'):
            yield Static(
                f'logregels m.b.t. {self._sw.naam} (id: {self._sw.id})',
                id='logsheader',
                classes='modaltitel',
            )  # type: ignore
            if self._logdata:
                for li in self._logdata:
                    yield LogItem(self._sw, li.datum, li.opmerking)  # type: ignore
            else:
                # er zijn nog geen opgeslagen logs, maak een nieuw LogItem
                yield LogItem(self._sw, nieuw=True)  # type: ignore

    def on_focus_first_widget(self):
        log('\n -- BewerkLogItems - on_focus_first_widget')
        lijst = self.query_one('#logitems').children
        if len(lijst) > 1:
            lijst[1].focus()

    async def verwijder_logitem(self, item: LogItem) -> None:

        item = item

        async def verwijder(bevestiging: bool) -> None:
            if not bevestiging:
                return

            if len(item.visible_siblings) > 1:
                volgende = item.visible_siblings[1]
            else:
                volgende = None
            log('voor remove, VOLGENDE:', volgende)
            item.verwijder_uit_db()
            await item.remove()

            self.app.notify(f'{item} verwijderd')
            if volgende:
                self.call_after_refresh(volgende.focus)
                volgende.call_after_refresh(
                    lambda: volgende.parent.scroll_home(animate=False)  # type: ignore
                )
            else:
                # het laatste LogItem is verwijderd, vervang het met een 'nieuwe'
                nieuw_item = LogItem(self._sw, nieuw=True)
                await self.screen.query_one('#logitems').mount(nieuw_item, after=0)
                nieuw_item.focus()

        bevestigingsvraag = 'LogItem definitief verwijderen?'
        if item.aangepast:
            bevestigingsvraag = 'LogItem is aangepast maar dat is nog niet opgeslagen, \nitem toch definitief verwijderen?'

        self.app.push_screen(Bevestigingsdialoog(bevestigingsvraag), verwijder)  # type: ignore

    async def on_key(self, event: Key) -> None:
        if isinstance(self.app.focused, LogItem):
            # als de focus in een Input zit, moet ie daar blijven

            if event.key in ('home', 'ctrl+left', 'ctrl+up'):
                lis = self.query('LogItem')
                if len(lis) > 1:
                    lis[0].focus()
            elif event.key in ('end', 'ctrl+right', 'ctrl+down'):
                lis = self.query('LogItem')
                if len(lis) > 1:
                    lis[-1].focus()
            elif event.key in ('down', 'right'):
                self.focus_next('LogItem')
            elif event.key in ('up', 'left'):
                self.focus_previous('LogItem')
            elif event.key == 'ctrl+n':
                log('.....nieuw logitem......')
                nieuw_item = LogItem(self._sw, nieuw=True)
                await self.screen.query_one('#logitems').mount(nieuw_item, after=0)
                self.post_message(FocusFirstWidget())
            elif event.key in ('delete', 'ctrl+d', 'f8'):
                item = self.app.focused
                if isinstance(item, LogItem):
                    await self.verwijder_logitem(item)
            elif event.key in ('enter', 'ctrl+s'):
                item = self.app.focused
                if isinstance(item, LogItem) and item.aangepast:
                    # stop event, doe je dat niet,
                    # dan komt de enter op de Bevestigingsdialoog terecht, en wordt er 'automatisch' bevestigd
                    event.stop()
                    try:
                        item.verwerk_aanpassingen()
                    except LogValidatieFout as fout:
                        fout.veld.focus()
                        self.app.notify(str(fout), severity='error')
