from datetime import date

from textual.validation import Validator, ValidationResult
from textual.widgets import Input

from models import Software


class LogDatumValidator(Validator):
    def __init__(self, software: Software) -> None:
        self.software = software

    def validate(self, value: str) -> ValidationResult:
        foutmelding = ''
        try:
            date.fromisoformat(value)
        except ValueError:
            foutmelding = 'gebruik een geldige datum in formaat jjjj-mm-dd'

        if foutmelding:
            self.app.notify(foutmelding, severity='error')
            return self.failure(foutmelding)

        return self.success()


class LogValidatieFout(Exception):
    def __init__(self, melding: str, veld: Input) -> None:
        super().__init__(melding)
        self.veld = veld
