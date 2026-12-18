from collections import namedtuple
import sqlite3

from textual import log

from maak_database import db_bestand, zorg_voor_database


def namedtuple_factory(cursor, row):
    fields = [column[0] for column in cursor.description]
    cls = namedtuple('Row', fields)
    return cls._make(row)


zorg_voor_database(db_bestand)
db = sqlite3.connect(db_bestand)

db.row_factory = namedtuple_factory
db.execute('pragma foreign_keys = ON;')  # default staat dat uit
db.execute(
    'pragma busy_timeout = 5000;'
)  # wacht max. 5 seconden ipv meteen een fout bij meer dan 1 schrijver
db.execute('pragma journal_mode = WAL;')  # veel sneller dan standaard
db.execute('pragma synchronous = NORMAL;')

queries = {
    'overzicht': """
        select 
            id as id,
            naam as naam,
            functionaliteit as functionaliteit,
            apptype_kort as apptype_kort,
            installatiemethode as installatiemethode,
            coalesce(commando, '-') as commando,
            coalesce(opmerkingen, ' ') as opmerkingen
        from overzicht
    """,
    'gefilterd_overzicht': """
        select 
            id as id,
            naam as naam,
            functionaliteit as functionaliteit,
            apptype_kort as apptype_kort,
            installatiemethode as installatiemethode,
            coalesce(commando, '-') as commando,
            coalesce(opmerkingen, ' ') as opmerkingen
        from overzicht
        where lower(naam) like :filter
           or lower(commando) like :filter
           or lower(functionaliteit) like :filter
    """,
    'sw_details': """
        select 
            sw.id, 
            sw.naam, 
            sw.functionaliteit, 
            coalesce(sw.commando, '-') as commando,
            a.omschrijving as apptype,
            sw.apptype_id,
            i.omschrijving as installatiemethode,
            sw.installatiemethode_id,
            coalesce(opmerkingen, ' ') as opmerkingen
        from software sw
        left join apptype a on (sw.apptype_id = a.id)
        left join installatiemethode i on (sw.installatiemethode_id = i.id)
        where sw.id = :id
    """,
    'log_regels': """
        select '|' || datum || '|' || opmerking || '|' as regel
        from log 
        where software_id = :id
        order by datum desc
    """,
    'log_entries': """
        select datum, opmerking 
        from log 
        where software_id = :id
        order by datum desc
    """,
    'log_entry': """
        select datum, opmerking 
        from log 
        where software_id = :id
        and datum = :datum
    """,
    'wijzig_log_entry': """
        update log set
            opmerking = :opmerking,
            datum = :nieuwe_datum
        where software_id = :id
        and datum = :datum
    """,
    'nieuwe_log_entry': """
        insert into log  (software_id, datum, opmerking)
        values (:id, :datum, :opmerking)
    """,
    'verwijder_log_entry': """
        delete from log 
        where software_id = :id
        and datum = :datum
    """,
    'log_datum_controle': """
        select count() as aantal 
        from log 
        where software_id = :id
        and datum = :datum
    """,
    'apptype_dd': """
        select omschrijving, id from apptype
    """,
    'installatiemethode_dd': """
        select omschrijving, id from installatiemethode
    """,
    'wijzig_software': """
        update software set 
            naam = :naam,
            functionaliteit = :functionaliteit,
            apptype_id = :apptype_id,
            installatiemethode_id = :installatiemethode_id,
            commando = :commando,
            opmerkingen = :omschrijving
        where id = :id
    """,
    'nieuwe_software': """
        insert into software 
            (naam, functionaliteit, apptype_id, installatiemethode_id, commando, opmerkingen)
            values 
            (:naam, :functionaliteit, :apptype_id, :installatiemethode_id, :commando, :omschrijving)
    """,
    'verwijder_software': """
        delete from software 
        where id = :id
    """,
}


def naam_query(q_naam, **kwargs):
    log(f'--- naam_query: {q_naam}')
    sql = queries[q_naam]
    yield from _sql_query(sql, **kwargs)


def naam_query_1rij(q_naam, **kwargs):
    log(f'--- naam_query_1rij: {q_naam}')
    sql = queries[q_naam]
    try:
        return next(_sql_query(sql, **kwargs))
    except StopIteration:
        return None


def _sql_query(sql, **kwargs):

    csr = db.cursor()
    if len(kwargs) > 0:
        csr.execute(sql, kwargs)
    else:
        csr.execute(sql)

    for rij in csr:
        yield rij


def dml_query(q_naam, **kwargs):
    log(f'--- dml_query: {q_naam}')
    sql = queries[q_naam]
    db.execute(sql, kwargs)
    db.commit()
