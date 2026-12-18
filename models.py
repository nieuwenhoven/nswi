from dataclasses import dataclass


@dataclass
class Software:
    id: int
    naam: str
    apptype_kort: str
    installatiemethode: str


@dataclass
class LogRegistratie:
    software_id: int
    datum: str
    opmerking: str
