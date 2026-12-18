from textual.message import Message


class Filter(Message):
    """Message met filterwaarde"""

    def __init__(self, waarde: str) -> None:
        self.waarde = waarde
        super().__init__()


class FocusFirstWidget(Message):
    def __init__(self) -> None:
        super().__init__()
