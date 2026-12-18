from typing import Any

from textual.app import ComposeResult
from textual.containers import Grid, HorizontalGroup
from textual.widget import Widget
from textual.widgets import Label, Markdown, Select

from db import naam_query
from models import Software


class ResponsiveGrid(Grid):
    def on_resize(self, event) -> None:
        width = event.size.width
        if width < 40:
            cols = 1
        elif width < 80:
            cols = 2
        elif width < 120:
            cols = 3
        elif width < 240:
            cols = 4
        else:
            cols = 5
        self.styles.grid_size_columns = cols


class SortwareAttribuutDD(Select):
    def __init__(self, query: str, **kwargs: Any) -> None:
        if query not in ('apptype_dd', 'installatiemethode_dd'):
            raise ValueError(
                f"'{query}' is geen geldige query voor SortwareAttribuutDD"
            )

        opties = [tuple(r) for r in naam_query(query)]
        kwargs['allow_blank'] = False
        super().__init__(options=opties, **kwargs)


class InvoerRegel(HorizontalGroup):
    def __init__(self, label: str, widget_: Widget) -> None:
        super().__init__()
        self._label = Label(label, classes='invoerlabel')
        widget_.classes = 'invoerwidget'
        self._widget = widget_

    def compose(self) -> ComposeResult:
        yield self._label
        yield self._widget


class ToonMarkdown(Markdown, can_focus=True):
    """Markdown die focusbaar is, zodat je er met Tab/klik op kunt landen."""
