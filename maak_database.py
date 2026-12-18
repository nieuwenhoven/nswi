from pathlib import Path
import sqlite3

ddl = {
    'apptype': """
        create table if not exists apptype (
            id integer primary key autoincrement,
            omschrijving text not null,
            kort text not null
        ) strict;
    """,
    'installatiemethode': """
        create table if not exists installatiemethode (
            id integer primary key autoincrement,
            omschrijving text not null
        ) strict;
    """,
    'software': """
        create table if not exists software (
            id integer primary key autoincrement,
            naam text not null,
            functionaliteit text,
            apptype_id integer,
            installatiemethode_id integer,
            commando text,
            opmerkingen text,
            foreign key (apptype_id) references apptype (id),
            foreign key (installatiemethode_id) references installatiemethode (id)
        ) strict;
    """,
    'log': """
        create table if not exists log (
            datum text not null CHECK(datum glob '[12][0-9][0-9][0-9]-[11][0-9]-[0-3][0-9]'),
            opmerking text,
            software_id integer,
            foreign key (software_id) references software (id),
            primary key (software_id, datum)
        ) strict;
    """,
    'overzicht': """
        create view if not exists overzicht as
            select 
            s.id,
            s.naam,
            s.functionaliteit,
            s.commando,
            apptype.omschrijving as apptype,
            apptype.kort as apptype_kort,
            installatiemethode.omschrijving as installatiemethode,
            opmerkingen
            from software s
            left join apptype on (s.apptype_id = apptype.id)
            left join installatiemethode on (s.installatiemethode_id = installatiemethode.id);
    """,
}


def init_tabel(db: sqlite3.Connection, tabel: str, data: str):
    csr = db.cursor()
    db.execute('begin')
    try:
        csr.execute(f'select count() from {tabel}')
        (aantal,) = csr.fetchone()
        if aantal > 0:
            csr.execute(f'delete from {tabel}')
            csr.execute(f"delete from sqlite_sequence where name = '{tabel}'")
        for stmt in data.split('\n'):
            stmt = stmt.strip()
            print(stmt)
            csr.execute(stmt.strip())
        db.commit()
    except Exception as e:
        print(f'fout bij vullen {tabel}:', e)
        db.rollback()


def vul_installatiemethode(db: sqlite3.Connection):
    data = """
        insert into "installatiemethode" ("id", "omschrijving") values (1, 'apt');
        insert into "installatiemethode" ("id", "omschrijving") values (2, 'snap');
        insert into "installatiemethode" ("id", "omschrijving") values (3, 'flatpak');
        insert into "installatiemethode" ("id", "omschrijving") values (4, 'uv tool');
        insert into "installatiemethode" ("id", "omschrijving") values (5, 'go install');
        insert into "installatiemethode" ("id", "omschrijving") values (6, 'cargo install');
        insert into "installatiemethode" ("id", "omschrijving") values (7, 'bouwen');
        insert into "installatiemethode" ("id", "omschrijving") values (8, 'git clone');
        insert into "installatiemethode" ("id", "omschrijving") values (9, 'appimage');
        insert into "installatiemethode" ("id", "omschrijving") values (99, 'anders');
    """
    init_tabel(db, 'installatiemethode', data)


def vul_apptype(db: sqlite3.Connection):
    data = """
        insert into "apptype" ("id", "omschrijving", "kort") values (1, 'desktop gui', 'gui');
        insert into "apptype" ("id", "omschrijving", "kort") values (2, 'cli', 'cli');
        insert into "apptype" ("id", "omschrijving", "kort") values (3, 'tui', 'tui');
        insert into "apptype" ("id", "omschrijving", "kort") values (4, 'font', 'font');
        insert into "apptype" ("id", "omschrijving", "kort") values (5, 'compiler/sdk', 'sdk');
        insert into "apptype" ("id", "omschrijving", "kort") values (6, 'runtime', 'rntm');
        insert into "apptype" ("id", "omschrijving", "kort") values (7, 'library', 'lib');
        insert into "apptype" ("id", "omschrijving", "kort") values (8, 'daemon', 'dmn');
        insert into "apptype" ("id", "omschrijving", "kort") values (9, 'configuratie', 'cfg');
    """
    init_tabel(db, 'apptype', data)


def maak_tabellen(db: sqlite3.Connection):
    for tabel, sql in ddl.items():
        try:
            print('maak tabel/view:', tabel)
            db.execute(sql)
        except Exception as e:
            print(f'fout bij maken tabel: {tabel}: ', e)
    print()


def zorg_voor_db_locatie(db_bestand: Path):
    if not db_bestand.parent.exists():
        print(f'directory voor database ({db_bestand.parent}) bestaat niet, maak aan')
        db_bestand.parent.mkdir(parents=True, exist_ok=True)


def maak_lege_datase(db_bestand: Path):
    with sqlite3.connect(db_bestand) as db:
        maak_tabellen(db)
        vul_installatiemethode(db)
        vul_apptype(db)
        # zorg dat er tenminste 1 rij is
        db.execute("""
           insert into "software" ("naam", "functionaliteit", "apptype_id", "installatiemethode_id", "commando", "opmerkingen") 
                values ('voorbeeld', 'doel van de software', 1, 99, 'commando', 'korte toelichting');
        """)


def zorg_voor_database(db_bestand: Path):
    if db_bestand.exists():
        return
    zorg_voor_db_locatie(db_bestand)
    maak_lege_datase(db_bestand)


db_bestand = Path.home() / '.config/fvn_tools/nswi.db'

if __name__ == '__main__':
    zorg_voor_database(db_bestand)
