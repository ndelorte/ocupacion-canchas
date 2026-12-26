"""Las consultas contra casos chicos calculados a mano.

Tarifas de prueba: $ 1.000 la hora sin luz, $ 2.000 con luz (desde las 18) y $ 800 la clase particular.
"""

import pytest

LUNES = "2026-01-05"


def por(filas, clave):
    return {f[clave]: f for f in filas}


def test_cada_media_hora_tiene_un_solo_estado(club):
    """Dos canchas de 17 a 20: 6 horas en total.

    Cancha 1: turno de 17:00 a 18:30 (1,5 h), cancelado de 18:30 a 19:30 (1 h), nada de 19:30 a 20 (0,5 h).
    Cancha 2: mantenimiento de 17 a 18 (1 h), torneo de 18 a 19 (1 h), clase particular de 19 a 20 (1 h).
    """
    consulta = club(
        [
            ("A", LUNES, 1, "17:00", "18:30", "dia", "confirmado", 2000),
            ("B", LUNES, 1, "18:30", "19:30", "dia", "cancelado", 2000, "2026-01-05 10:00", "cliente"),
            ("C", LUNES, 2, "18:00", "19:00", "torneo", "confirmado", 0),
            ("D", LUNES, 2, "19:00", "20:00", "clase_particular", "confirmado", 800),
        ],
        cierres=[(LUNES, 2, "17:00", "18:00", "mantenimiento")],
        canchas=(1, 2),
    )
    estados = por(consulta("horas_por_estado"), "estado")
    assert {e: f["horas"] for e, f in estados.items()} == {
        "ocupado": 2.5, "cancelado sin reventa": 1, "sin reserva": 0.5, "mantenimiento": 1, "torneo": 1,
    }  # fmt: skip
    assert estados["ocupado"]["ingreso"] == 2800
    assert estados["cancelado sin reventa"]["valor_de_lista_vacio"] == 2000  # 1 h con luz
    assert estados["sin reserva"]["valor_de_lista_vacio"] == 1000  # media hora con luz

    resumen = consulta("resumen")[0]
    assert resumen["horas_disponibles"] == 4  # 6 h menos mantenimiento y torneo
    assert resumen["ocupacion"] == 62.5  # 2,5 de 4
    assert resumen["ingreso"] == 2800
    assert resumen["valor_techo"] == 3000

    horas = por(consulta("ocupacion_por_hora"), "hora")
    assert [horas[h]["ocupacion"] for h in (17, 18, 19)] == [100, 50, 50]


def test_la_lluvia_cierra_todas_las_canchas_y_no_cuenta_como_ocupada(club):
    consulta = club(
        [("A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", 1000)],  # nadie lo canceló en el sistema
        cierres=[(LUNES, "", "17:00", "19:00", "lluvia")],
        canchas=(1, 2),
    )
    estados = por(consulta("horas_por_estado"), "estado")
    assert {e: f["horas"] for e, f in estados.items()} == {"lluvia": 4, "sin reserva": 2}
    assert consulta("resumen")[0]["ingreso"] == 0


def test_rango_recuperable_sin_contar_dos_veces_lo_cancelado(club):
    """Cuatro lunes de 12 a 14, una cancha: se juegan 0, 1, 1 y 2 horas.

    Ocupación semanal: 0, 50, 50 y 100 %. El percentil 75 es 62,5 %, o sea 1,25 h por semana.
    Falta para llegar: 1,25 + 0,25 + 0,25 + 0 = 1,75 h.
    La primera semana tuvo 1 h cancelada: es el mínimo y ya está dentro de esas 1,75 h.
    """
    consulta = club(
        [
            ("A", "2026-01-05", 1, "12:00", "13:00", "dia", "cancelado", 1000, "2026-01-05 09:00", "cliente"),
            ("B", "2026-01-12", 1, "12:00", "13:00", "dia", "confirmado", 1000),
            ("C", "2026-01-19", 1, "12:00", "13:00", "fijo", "confirmado", 1000),
            ("D", "2026-01-26", 1, "12:00", "14:00", "dia", "confirmado", 2000),
        ],
        abre="12:00", cierra="14:00", hasta="2026-02-01",
    )  # fmt: skip
    (franja,) = consulta("valor_por_franja")
    assert franja["ocupacion"] == 50
    assert franja["ocupacion_semana_buena"] == 62.5
    assert (franja["horas_vacias"], franja["valor_techo"]) == (4, 4000)
    assert (franja["horas_min"], franja["valor_min"]) == (1, 1000)
    assert (franja["horas_max"], franja["valor_max"]) == (1.8, 1750)  # 1,75 h redondeadas

    resumen = consulta("resumen")[0]
    assert (resumen["min_sobre_ingreso"], resumen["max_sobre_ingreso"]) == (25, 43.8)  # sobre $ 4.000


def test_punto_de_equilibrio_del_descuento(club):
    """Dos lunes de 12 a 15, una cancha, $ 2.000 de ingreso por semana (2 h) y 1 h vacía.

    Con 20 % se pierden $ 400 y cada hora nueva deja $ 800: empata con 0,5 h (la mitad de lo vacío).
    Si 30 % se mudó de otro horario, cada hora deja $ 500: empata con 0,8 h.
    """
    consulta = club(
        [
            ("A", "2026-01-05", 1, "12:00", "14:00", "dia", "confirmado", 2000),
            ("B", "2026-01-12", 1, "12:00", "14:00", "fijo", "confirmado", 2000),
        ],
        abre="12:00", cierra="15:00", hasta="2026-01-18",
    )  # fmt: skip
    filas = {(float(f["descuento"]), float(f["mudados"])): f for f in consulta("descuento")}
    assert filas[0.2, 0]["ingreso_semanal"] == 2000
    assert filas[0.2, 0]["horas_vacias"] == 1
    assert filas[0.2, 0]["horas_para_empatar"] == 0.5
    assert filas[0.2, 0]["porcentaje_de_lo_vacio"] == 50
    assert filas[0.2, 0.3]["horas_para_empatar"] == 0.8


def test_las_clases_no_reciben_el_descuento(club):
    """El descuento es para quien alquila: una particular ocupa la hora pero no suma a lo que se pierde."""
    consulta = club(
        [("A", LUNES, 1, "12:00", "13:00", "clase_particular", "confirmado", 800)], abre="12:00", cierra="15:00"
    )
    assert all(not f["ingreso_semanal"] for f in consulta("descuento"))


def test_cancelaciones_segun_el_aviso(club):
    consulta = club(
        [
            # 7 h antes y nadie la tomó: 1 h perdida.
            ("A", LUNES, 1, "17:00", "18:00", "dia", "cancelado", 1000, "2026-01-05 10:00", "cliente"),
            # 25 h antes y se revendió.
            ("B", LUNES, 1, "18:00", "19:00", "fijo", "liberado", 2000, "2026-01-04 17:00", "cliente"),
            ("C", LUNES, 1, "18:00", "19:00", "dia", "confirmado", 2000),
            # Exactamente 72 h antes: cae en «72 h o más». Se cancela dos veces y vale la última.
            ("D", LUNES, 1, "19:00", "20:00", "dia", "cancelado", 2000, "2026-01-01 19:00", "cliente"),
            ("E", LUNES, 1, "19:00", "20:00", "dia", "cancelado", 2000, "2026-01-02 19:00", "cliente"),
            # Por lluvia: no es una decisión del cliente.
            ("F", LUNES, 2, "17:00", "18:00", "dia", "cancelado", 1000, "2026-01-05 16:00", "lluvia"),
        ],
        canchas=(1, 2),
    )
    filas = [(f["aviso"], f["horas_canceladas"], f["horas_revendidas"], f["valor_perdido"]) for f in
             consulta("cancelaciones")]  # fmt: skip
    assert filas == [("1. Menos de 24 h", 1, 0, 1000), ("2. De 24 a 72 h", 1, 1, 0), ("3. 72 h o más", 1, 0, 2000)]


@pytest.mark.parametrize(
    ("precio", "sin_luz", "con_luz"),
    [
        (1500, 500, 1000),  # tarifa de lista: media hora de cada una
        (3000, 1000, 2000),  # otro precio: se reparte en la misma proporción
        ("", 500, 1000),  # vacío: vale la lista
        (15000, 500, 1000),  # un cero de más: vale la lista
        ("$ 1.500", 500, 1000),
        (0, 0, 0),  # gratis de verdad, no es un error
    ],
)
def test_precio_de_un_turno_que_cruza_la_hora_de_la_luz(club, precio, sin_luz, con_luz):
    """De 17:30 a 18:30: media hora sin luz ($ 500) y media con luz ($ 1.000)."""
    consulta = club([("A", LUNES, 1, "17:30", "18:30", "dia", "confirmado", precio)])
    assert consulta("resumen")[0]["ingreso"] == sin_luz + con_luz
    ingreso = {f["franja"][:5]: f["ingreso_semanal"] or 0 for f in consulta("descuento")}
    assert ingreso == {"Tarde": sin_luz, "Noche": con_luz}
