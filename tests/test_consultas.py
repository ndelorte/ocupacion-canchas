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
    assert estados["ocupado"]["porcentaje_del_total"] == 41.7  # 2,5 de 6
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
    """Dos lunes de 12 a 15, una cancha: $ 2.000 de ingreso por semana (2 h).

    Con 20 % se pierden $ 400 y cada hora nueva deja $ 800: empata con 0,5 h.
    Si 30 % se mudó de otro horario, cada hora deja $ 500: empata con 0,8 h.
    La primera semana juegan 1 h y la segunda 3 h: percentil 75 = 5/6 de 3 h = 2,5 h.
    A la primera le faltan 1,5 h, una de ellas cancelada; a la segunda, nada. Por semana: 0,75 h
    en total y 0,25 h sin contar lo cancelado.
    """
    consulta = club(
        [
            ("A", "2026-01-05", 1, "12:00", "13:00", "dia", "confirmado", 1000),
            ("B", "2026-01-05", 1, "13:00", "14:00", "dia", "cancelado", 1000, "2026-01-05 09:00", ""),
            ("C", "2026-01-12", 1, "12:00", "15:00", "fijo", "confirmado", 3000),
        ],
        abre="12:00", cierra="15:00", hasta="2026-01-18",
    )  # fmt: skip
    filas = {(float(f["descuento"]), float(f["mudados"])): f for f in consulta("descuento")}
    assert filas[0.2, 0]["ingreso_semanal"] == 2000
    assert filas[0.2, 0]["horas_vacias"] == 1
    assert filas[0.2, 0]["horas_para_empatar"] == 0.5
    assert filas[0.2, 0]["porcentaje_de_lo_vacio"] == 50
    assert filas[0.2, 0.3]["horas_para_empatar"] == 0.8
    assert filas[0.2, 0]["horas_max"] == 0.8  # 0,75 redondeado
    assert filas[0.2, 0]["horas_max_sin_canceladas"] in (0.2, 0.3)  # 0,25: el redondeo puede caer a cualquier lado


def test_la_hora_nueva_se_valua_a_la_tarifa_de_lo_que_esta_vacio(club):
    """De 17 a 18 (sin luz) está ocupado y de 18 a 20 (con luz), vacío: la noche vale $ 2.000."""
    consulta = club([("A", LUNES, 1, "18:00", "19:00", "dia", "confirmado", 2000)], abre="17:00")
    tarifas = {f["franja"][:5]: f["tarifa"] for f in consulta("descuento")}
    assert tarifas == {"Tarde": 1000, "Noche": 2000}


def test_semana_buena_valua_lo_que_falta_a_la_tarifa_de_lo_vacio(club):
    """Dos semanas de 18 a 20, con luz: 0 y 1 h jugadas. El percentil 75 es 0,75 h: le faltan a la primera."""
    consulta = club(
        [("A", "2026-01-12", 1, "18:00", "19:00", "dia", "confirmado", 2000)],
        abre="18:00", cierra="20:00", hasta="2026-01-18",
    )  # fmt: skip
    (franja,) = consulta("valor_por_franja")
    assert franja["valor_max"] == 1500  # 0,75 h a $ 2.000
    resumen = consulta("resumen")[0]
    assert (resumen["horas_vacias"], resumen["horas_min"], resumen["valor_max"]) == (3, 0, 1500)


def test_sabado_y_domingo_van_a_su_propio_grupo(club):
    """Una cancha de 17 a 18, de lunes a domingo. Se juega el sábado entero y media franja del viernes."""
    consulta = club(
        [
            ("A", "2026-01-09", 1, "17:00", "18:00", "dia", "confirmado", 1000),
            ("B", "2026-01-10", 1, "17:00", "18:00", "dia", "confirmado", 1000),
        ],
        cierra="18:00", hasta="2026-01-11", dias=range(1, 8),
    )  # fmt: skip
    filas = [(f["dia"], f["horas_disponibles"], f["ocupacion"]) for f in consulta("valor_por_franja")]
    assert filas == [("Lunes a viernes", 5, 20), ("Sábado", 1, 100), ("Domingo", 1, 0)]


def test_una_franja_sin_turnos_que_paguen_no_rompe_el_descuento(club):
    consulta = club([], hasta="2026-01-05")
    assert all(f["ingreso_semanal"] == 0 and f["horas_para_empatar"] == 0 for f in consulta("descuento"))


def test_las_clases_no_reciben_el_descuento(club):
    """El descuento es para quien alquila: una particular ocupa la hora pero no suma a lo que se pierde."""
    consulta = club(
        [("A", LUNES, 1, "12:00", "13:00", "clase_particular", "confirmado", 800)], abre="12:00", cierra="15:00"
    )
    assert all(not f["ingreso_semanal"] for f in consulta("descuento"))


def test_cancelaciones_segun_el_aviso(club):
    """Una cancha de 9 a 17: cada turno ocupa una hora sin luz ($ 1.000)."""

    def cancelado(id_, hora, cuando, motivo="cliente"):
        return (id_, LUNES, 1, f"{hora:02d}:00", f"{hora + 1:02d}:00", "dia", "cancelado", 1000, cuando, motivo)

    def tomado(id_, hora, tipo="dia"):
        return (id_, LUNES, 1, f"{hora:02d}:00", f"{hora + 1:02d}:00", tipo, "confirmado", 1000)

    consulta = club(
        [
            cancelado("A", 9, "2026-01-04 10:00"),  # 23 h antes: menos de 24
            cancelado("B", 10, "2026-01-04 10:00"),  # 24 h justas: tramo siguiente
            tomado("C", 10),  # y se revendió
            cancelado("D", 11, "2025-12-30 11:00"),  # se canceló 6 días antes...
            cancelado("E", 11, "2026-01-05 10:00"),  # ...se volvió a tomar y se canceló 1 h antes: vale la última
            cancelado("F", 12, "2026-01-02 12:00"),  # 72 h justas
            cancelado("G", 13, "", ""),  # sin fecha ni motivo: igual cuenta
            cancelado("H", 14, "2026-01-05 13:00", "Lluvia"),  # no es una decisión del cliente
            cancelado("I", 15, "2026-01-05 10:00"),
            tomado("J", 15, "torneo"),  # la hora la usó un torneo: no se perdió
        ],
        abre="09:00", cierra="17:00",
    )  # fmt: skip
    filas = [
        (f["aviso"][:1], f["horas_canceladas"], f["horas_revendidas"], f["porcentaje_revendido"], f["valor_perdido"])
        for f in consulta("cancelaciones")
    ]
    assert filas == [("1", 2, 0, 0, 2000), ("2", 1, 1, 100, 0), ("3", 1, 0, 0, 1000), ("4", 1, 0, 0, 1000)]
    # Si las 2 h del primer tramo se revendieran como las del segundo (100 %), se recuperan 2 h.
    primero, segundo, tercero, sin_fecha = consulta("cancelaciones")
    assert (primero["horas_si_avisan_antes"], primero["valor_si_avisan_antes"]) == (2, 2000)
    assert tercero["horas_si_avisan_antes"] is None and sin_fecha["horas_si_avisan_antes"] is None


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
