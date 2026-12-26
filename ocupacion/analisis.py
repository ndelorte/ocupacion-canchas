"""Carga los CSV en DuckDB y corre las consultas de sql/."""

import csv
from pathlib import Path

import duckdb

SQL = Path(__file__).resolve().parents[1] / "sql"
ENTRADAS = ("turnos", "cierres", "horarios", "canchas", "tarifas", "luz", "periodo")


def preparar(datos: Path) -> duckdb.DuckDBPyConnection:
    """Base en memoria con las tablas limpias. Los CSV entran como texto: limpiar es tarea del SQL."""
    con = duckdb.connect()
    con.execute("set threads = 1")  # sumar decimales siempre en el mismo orden: mismo resultado
    for nombre in ENTRADAS:
        con.read_csv(str(datos / f"{nombre}.csv"), header=True, all_varchar=True).to_table(f"{nombre}_csv")
    for archivo in sorted((SQL / "modelo").glob("*.sql")):
        con.execute(archivo.read_text(encoding="utf-8"))
    problemas = con.execute((SQL / "control.sql").read_text(encoding="utf-8")).fetchall()
    if problemas:
        raise ValueError("Hay que corregir los datos del club:\n" + "\n".join(f"- {p}" for (p,) in problemas))
    return con


def consultar(con: duckdb.DuckDBPyConnection, nombre: str) -> list[dict]:
    resultado = con.execute((SQL / "consultas" / f"{nombre}.sql").read_text(encoding="utf-8"))
    columnas = [c[0] for c in resultado.description]
    return [dict(zip(columnas, fila, strict=True)) for fila in resultado.fetchall()]


def consultar_todo(con: duckdb.DuckDBPyConnection) -> dict[str, list[dict]]:
    return {a.stem: consultar(con, a.stem) for a in sorted((SQL / "consultas").glob("*.sql"))}


def guardar(filas: list[dict], archivo: Path) -> None:
    with archivo.open("w", encoding="utf-8", newline="") as f:
        salida = csv.DictWriter(f, list(filas[0]), lineterminator="\n")
        salida.writeheader()
        salida.writerows(filas)
