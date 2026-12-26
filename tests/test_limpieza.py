import pytest

from ocupacion.analisis import preparar

LUNES = "2026-01-05"


def problemas(consulta):
    return {f["problema"]: f["cantidad"] for f in consulta("calidad") if f["cantidad"]}


def test_formatos_distintos_del_mismo_dato(club):
    consulta = club([
        ("A", "05/01/2026", "Cancha 1", "17:00", "18:00", " Día", "CONFIRMADO", "$ 1.000"),
        ("B", LUNES, "1", "18:00", "19:00", "Clase particular", "confirmado", "800"),
    ])  # fmt: skip
    assert problemas(consulta) == {}
    assert consulta("resumen")[0]["ingreso"] == 1800


def test_cada_descarte_tiene_su_motivo(club):
    bueno = ["A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", 1000]

    def con(**cambios):
        campos = ["id", "fecha", "cancha", "desde", "hasta", "tipo", "estado", "precio"]
        return [cambios.get(c, v) for c, v in zip(campos, bueno, strict=True)]

    casos = {
        "renglón repetido": con(),
        "sin id": con(id=""),
        "fecha ilegible": con(id="B", fecha="2026-02-30"),
        "fuera del período": con(id="C", fecha="2062-01-05"),
        "cancha inexistente": con(id="D", cancha=9),
        "hora ilegible": con(id="E", desde="tarde"),
        "fuera del horario del club": con(id="G", desde="16:00"),
        "tipo desconocido": con(id="H", tipo=""),
        "estado desconocido": con(id="I", estado=""),
    }
    consulta = club([bueno, *casos.values()])
    assert problemas(consulta) == {f"descartado: {motivo}": 1 for motivo in casos}
    assert consulta("resumen")[0]["ingreso"] == 1000


def test_un_dia_sin_horario_esta_cerrado(club):
    consulta = club([("A", "2026-01-06", 1, "17:00", "18:00", "dia", "confirmado", 1000)], hasta="2026-01-06")
    assert problemas(consulta) == {"descartado: fuera del horario del club": 1}


def test_dos_turnos_en_la_misma_cancha_se_cuentan_una_vez(club):
    consulta = club([
        ("A", LUNES, 1, "17:00", "18:00", "fijo", "confirmado", 900),
        ("B", LUNES, 1, "17:30", "18:30", "dia", "confirmado", 1500),
    ])  # fmt: skip
    resumen = consulta("resumen")[0]
    # A completo (900, el precio que se cargó) y la media hora con luz de B que no pisa a nadie (1.000).
    assert resumen["ingreso"] == 1900
    assert resumen["ocupacion"] == 50  # 1,5 de 3 horas
    assert problemas(consulta) == {"contado una vez: medias horas con dos turnos confirmados": 1}


@pytest.mark.parametrize(("desde", "hasta"), [("17:10", "18:00"), ("17:00", "18:10"), ("18:00", "17:00")])
def test_horario_invalido(club, desde, hasta):
    consulta = club([("A", LUNES, 1, desde, hasta, "dia", "confirmado", 1000)])
    assert problemas(consulta) == {"descartado: horario inválido": 1}


def test_un_turno_que_termina_despues_del_cierre_se_descarta(club):
    consulta = club([("A", LUNES, 1, "19:30", "20:30", "dia", "confirmado", 1000)])
    assert problemas(consulta) == {"descartado: fuera del horario del club": 1}


def test_el_torneo_le_gana_al_turno_que_lo_pisa(club):
    consulta = club([
        ("A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", 1000),
        ("B", LUNES, 1, "17:00", "18:00", "torneo", "confirmado", 0),
    ])  # fmt: skip
    assert consulta("resumen")[0]["ingreso"] == 0
    assert consulta("resumen")[0]["horas_disponibles"] == 2


@pytest.mark.parametrize(
    ("estado", "cancelado_el"), [("cancelado", "2026-01-05 10:00"), ("cancelado", ""), ("liberado", "")]
)
@pytest.mark.parametrize("al_reves", [False, True])
def test_si_un_id_se_repite_vale_el_que_registra_la_cancelacion(club, estado, cancelado_el, al_reves):
    turno = ("A", LUNES, 1, "17:00", "18:00", "dia")
    renglones = [(*turno, "confirmado", 1000), (*turno, estado, 1000, cancelado_el, "cliente")]
    consulta = club(renglones[::-1] if al_reves else renglones)
    assert consulta("resumen")[0]["ingreso"] == 0
    assert consulta("resumen")[0]["valor_min"] == 1000


def test_lo_corregido_queda_anotado(club):
    consulta = club(
        [
            ("A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", ""),
            ("B", LUNES, 1, "18:00", "19:00", "dia", "confirmado", 6001),  # más de 3 veces $ 2.000
            ("C", LUNES, 1, "19:00", "20:00", "dia", "confirmado", 6000),  # justo 3 veces: se acepta
            ("D", LUNES, 2, "17:00", "18:00", "dia", "confirmado", 1000),  # llovió y nadie lo canceló
        ],
        cierres=[(LUNES, 2, "17:00", "18:00", " Lluvia")],
        canchas=(1, 2),
    )
    assert problemas(consulta) == {
        "corregido: precio vacío o con error de tipeo": 2,
        "no contado: turnos confirmados en horas de lluvia": 1,
    }
    assert consulta("resumen")[0]["ingreso"] == 1000 + 2000 + 6000


def test_horas_con_segundos(club):
    consulta = club(
        [("A", LUNES, 1, "17:00:00", "18:00:00", "dia", "cancelado", 1000, "2026-01-05 10:00:00", "")],
        cierres=[(LUNES, "", "19:00:00", "20:00:00", "lluvia")],
    )
    assert [(f["aviso"][:1], f["horas_perdidas"]) for f in consulta("cancelaciones")] == [("1", 1)]
    assert consulta("resumen")[0]["horas_disponibles"] == 2


@pytest.mark.parametrize(
    ("cambio", "mensaje"),
    [
        ({"cierra": "24:00"}, "horarios.csv"),
        ({"cierra": "00:00"}, "horarios.csv"),
        ({"cierres": [(LUNES, "", "tarde", "20:00", "lluvia")]}, "cierres.csv"),
        ({"cierres": [(LUNES, "", "19:00", "18:00", "lluvia")]}, "cierres.csv"),
        ({"meses_con_luz": range(2, 13)}, "luz.csv.*mes 1"),
        ({"meses_con_luz": [*range(1, 13), 1]}, "luz.csv: renglón repetido"),
        ({"dias": (1, 1)}, "horarios.csv: renglón repetido"),
        ({"canchas": (1, 1)}, "canchas.csv: renglón repetido"),
    ],
)
def test_un_error_en_los_datos_del_club_corta_con_un_mensaje(club, cambio, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        club([], **cambio)


def test_ningun_renglon_desaparece(club, tmp_path):
    club([("A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", 1000), ("B", "??", 1, "x", "y", "z", "w")])
    con = preparar(tmp_path)
    assert con.execute("select count(*) from turnos_revisados").fetchone()[0] == 2


def test_una_clase_grupal_sin_precio_ocupa_pero_no_suma_ingreso(club):
    consulta = club([("A", LUNES, 1, "17:00", "18:00", "clase_grupal", "confirmado", "")])
    assert consulta("resumen")[0]["ingreso"] == 0
    assert consulta("resumen")[0]["ocupacion"] == 33.3
