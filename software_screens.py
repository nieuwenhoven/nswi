from types import SimpleNamespace
from textwrap import dedent

from textual import log, on
from textual.app import ComposeResult
from textual.containers import HorizontalGroup, VerticalGroup
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Markdown, Static, TextArea

from db import dml_query, naam_query, naam_query_1rij
from dialogs import Bevestigingsdialoog
from messages import Filter, FocusFirstWidget
from models import Software
from widgets import InvoerRegel, ResponsiveGrid, SortwareAttribuutDD


class SoftwareItem(VerticalGroup):
    data = Software(-1, '', '', '')

    can_focus = True

    def __init__(self, software: Software) -> None:
        super().__init__()
        self.data = software

    def on_click(self) -> None:
        self.focus()

    def on_blur(self) -> None:
        self.remove_class('focus')
        log('>>> blur', self.classes)

    def on_focus(self) -> None:
        self.add_class('focus')
        log('>>> focus', self.classes)

    def compose(self) -> ComposeResult:
        yield Static(self.data.apptype_kort, classes='swkop')
        yield Static(self.data.naam)
        yield Static(self.data.installatiemethode, classes='swinst')


class Softwarelijst(ResponsiveGrid):
    data: reactive[dict[str, Software]] = reactive(dict, recompose=True)

    def __init__(self):
        log('\n -- Softwarelijst - __init__')
        super().__init__()
        self.data = {rij.id: rij for rij in naam_query('overzicht')}

    def compose(self) -> ComposeResult:
        log('\n -- Softwarelijst - compose')

        for id in self.data:
            software = self.data[id]
            yield SoftwareItem(software)

        self.post_message(FocusFirstWidget())

    def on_mount(self):
        log('\n -- Softwarelijst - on_mount')

    def on_filter(self, message: Filter):
        log('\n -- Softwarelijst - on_filter', message.waarde)
        if message.waarde:
            self.data = {
                rij.id: rij
                for rij in naam_query(
                    'gefilterd_overzicht', filter=f'%{message.waarde.lower()}%'
                )
            }
            if len(self.data) == 0:
                self.app.notify('filter levert geen resultaten')
        else:
            self.data = {rij.id: rij for rij in naam_query('overzicht')}
        self.mutate_reactive(Softwarelijst.data)


class BewerkSoftwareDetails(ModalScreen):
    BINDINGS = [('escape', 'verwerp_aanpassingen', 'Pop screen')]

    def __init__(self, id, nieuw=False):
        super().__init__()
        self.software_id = id
        self.nieuw = nieuw
        if nieuw:
            self.software_id = None
            self.sw = SimpleNamespace(
                id=None,
                naam='',
                functionaliteit='',
                commando='',
                apptype_id=1,
                installatiemethode_id=1,
                opmerkingen='',
            )
        else:
            self.sw = naam_query_1rij('sw_details', id=self.software_id)

    def action_verwerp_aanpassingen(self):
        def echt_annuleren(ja: bool | None) -> None:
            if ja:
                self.app.pop_screen()

        input_data = self.controleer_invoer(onderdruk_melding=True)
        if self.nieuw and len(input_data) == 0:
            self.app.pop_screen()
            return

        if (
            len(input_data) == 0
            or self.sw.naam != input_data['naam']  # type: ignore
            or self.sw.functionaliteit != input_data['functionaliteit']  # type: ignore
            or self.sw.commando != input_data['commando']  # type: ignore
            or self.sw.apptype_id != input_data['apptype_id']  # type: ignore
            or self.sw.installatiemethode_id != input_data['installatiemethode_id']  # type: ignore
            or self.sw.opmerkingen != input_data['omschrijving']  # type: ignore
        ):
            self.app.push_screen(
                Bevestigingsdialoog('Eventuele aanpassingen verwerpen?'), echt_annuleren
            )
        else:
            self.app.pop_screen()

    def compose(self):
        with VerticalGroup():
            if self.nieuw:
                yield Static('Nieuwe registratie', classes='modaltitel')  # type: ignore
            else:
                yield Static(f'{self.sw.naam} (id: {self.sw.id})', classes='modaltitel')  # type: ignore
            yield InvoerRegel(
                'Naam',
                Input(value=self.sw.naam, id='naam'),  # type: ignore
            )  # typd: ignore
            yield InvoerRegel(
                'Functie',
                Input(value=self.sw.functionaliteit, id='functionaliteit'),  # type: ignore
            )  # typd: ignore
            yield InvoerRegel(
                'Type',
                SortwareAttribuutDD(
                    'apptype_dd',
                    prompt='type',
                    value=self.sw.apptype_id,  # type: ignore
                    id='apptype_id',
                ),
            )
            yield InvoerRegel(
                'Installatie',
                SortwareAttribuutDD(
                    'installatiemethode_dd',
                    prompt='installatie',
                    value=self.sw.installatiemethode_id,  # type: ignore
                    id='installatiemethode_id',
                ),
            )
            yield InvoerRegel(
                'Commando',
                Input(value=self.sw.commando, id='commando'),  # type: ignore
            )  # typd: ignore
            yield InvoerRegel(
                'Omschrijving',
                TextArea(
                    language='markdown',
                    id='omschrijving',
                    text=self.sw.opmerkingen,  # type: ignore
                ),
            )
            with HorizontalGroup():
                yield Static('', classes='invoerlabel')
                yield Button('OK', classes='invoerknop ok', flat=True)
                yield Button('Annuleer', classes='invoerknop cancel', flat=True)

    def controleer_invoer(self, onderdruk_melding=False) -> dict:
        """retourneert een dict met de inhoud van de nieuwe of gewijzigde software als er
        geen invoerfouten zijn.
        Als er wel fouten zijn, wordt er een lege dictionary geretoureert. De fouten worden
        via een notificatie worden gemeld.
        Met @onderdruk_melding kan worden voorkomen dat geconstateerde fouten worden getoond in de DOM
        """
        w_naam = self.query_one('#naam')
        w_functionaliteit = self.query_one('#functionaliteit')
        w_apptype_id = self.query_one('#apptype_id')
        w_installatiemethode_id = self.query_one('#installatiemethode_id')
        w_commando = self.query_one('#commando')
        w_omschrijving = self.query_one('#omschrijving')

        data = {
            'naam': w_naam.value,  # type: ignore
            'functionaliteit': w_functionaliteit.value,  # type: ignore
            'apptype_id': w_apptype_id.value,  # type: ignore
            'installatiemethode_id': w_installatiemethode_id.value,  # type: ignore
            'commando': w_commando.value,  # type: ignore
            'omschrijving': w_omschrijving.text,  # type: ignore
        }
        if data['naam'].strip() == '' and not onderdruk_melding:
            w_naam.add_class('fout')
            self.app.notify('naam ontbreekt')
            w_naam.focus()
            return {}
        else:
            if data['commando'].strip() == '':
                data['commando'] = '-'  # type: ignore
                w_commando.value = '-'  # type: ignore
            w_naam.remove_class('fout')

        return data

    @on(Button.Pressed, '.ok')
    def ok(self) -> None:
        gevalideerde_data = self.controleer_invoer()
        if len(gevalideerde_data) > 0:
            if self.nieuw:
                dml_query('nieuwe_software', **gevalideerde_data)
            else:
                gevalideerde_data['id'] = self.software_id
                dml_query('wijzig_software', **gevalideerde_data)
            self.app.notify(
                f'gegevens van {self.sw.naam} opgeslagen'  # type: ignore
            )
            self.app.reload()  # ververs software_lijst op hoofdscherm
            self.app.pop_screen()

    @on(Button.Pressed, '.cancel')
    def annuleer(self) -> None:
        self.action_verwerp_aanpassingen()


class ToonSoftwareDetails(ModalScreen):
    BINDINGS = [
        ('space,enter,f3', 'app.pop_screen', 'Pop screen'),
        ('escape', 'app.pop_screen', 'Pop screen'),
    ]

    def __init__(self, id):
        super().__init__()
        self.software_id = id

    def _markdown(self) -> str:
        sw = naam_query_1rij('sw_details', id=self.software_id)
        assert sw, (
            f'geen data gevonden voor software.id={self.software_id}; dit zou niet voor mogen komen'
        )
        md = f"""
# {sw.naam}

functie: `{sw.functionaliteit}`

type: `{sw.apptype}`

installatie: `{sw.installatiemethode}`

## commando
    {sw.commando}
## omschrijving

{sw.opmerkingen}
"""

        log_kop = dedent("""
            ## log

            | datum | omschrijving |
            | --- | --- |
        """)

        log_regels = '\n'.join(
            [rij.regel for rij in naam_query('log_regels', id=self.software_id)]
        )

        if log_regels:
            md += log_kop + log_regels

        return md

    def compose(self):
        markdown = self._markdown()
        yield Markdown(markdown, id='sw_details')
