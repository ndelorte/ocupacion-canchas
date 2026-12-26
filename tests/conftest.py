"""Arma clubes diminutos en una carpeta temporal para poder calcular el resultado a mano."""

import csv

import pytest

from ocupacion.analisis import consultar, preparar

TARIFAS = [("sin_luz", 1000), ("con_luz", 2000), ("clase_particular", 800)]
TURNO = ["id", "fecha", "cancha", "desde", "hasta", "tipo", "estado", "precio", "cancelado_el", "motivo_cancelacion"]


@pytest.fixture
def club(tmp_path):
    """club(turnos, cierres, ...) devuelve una función que corre una consulta de sql/consultas."""

    def escribir(nombre, columnas, filas):
        with (tmp_path / f"{nombre}.csv").open("w", encoding="utf-8", newline="") as f:
            salida = csv.writer(f)
            salida.writerow(columnas)
            salida.writerows(filas)

    def armar(
        turnos, cierres=(), canchas=(1,), abre="17:00", cierra="20:00", desde="2026-01-05", hasta="2026-01-05",
        dias=(1,), meses_con_luz=range(1, 13), luz="18:00",
    ):  # fmt: skip
        # El 5/1/2026 es lunes. Salvo que se pida otra cosa, solo abre los lunes.
        escribir("turnos", TURNO, [list(t) + [""] * (len(TURNO) - len(t)) for t in turnos])
        escribir("cierres", ["fecha", "cancha", "desde", "hasta", "motivo"], cierres)
        escribir("canchas", ["numero"], [[c] for c in canchas])
        escribir("horarios", ["dia_semana", "abre", "cierra"], [(d, abre, cierra) for d in dias])
        escribir("tarifas", ["concepto", "precio_hora"], TARIFAS)
        escribir("luz", ["mes", "desde"], [(m, luz) for m in meses_con_luz])
        escribir("periodo", ["desde", "hasta"], [(desde, hasta)])
        con = preparar(tmp_path)
        return lambda nombre: consultar(con, nombre)

    return armar
