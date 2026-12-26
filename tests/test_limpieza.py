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
        "horario inválido": con(id="F", desde="17:10", hasta="18:10"),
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
        ("A", LUNES, 1, "17:00", "18:00", "fijo", "confirmado", 1000),
        ("B", LUNES, 1, "17:30", "18:30", "dia", "confirmado", 1500),
    ])  # fmt: skip
    resumen = consulta("resumen")[0]
    # A completo (1.000) y la media hora con luz de B que no pisa a nadie (1.000).
    assert resumen["ingreso"] == 2000
    assert resumen["ocupacion"] == 50  # 1,5 de 3 horas
    assert problemas(consulta) == {"contado una vez: medias horas con dos turnos confirmados": 1}


def test_si_un_id_se_repite_vale_el_que_registra_la_cancelacion(club):
    consulta = club([
        ("A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", 1000),
        ("A", LUNES, 1, "17:00", "18:00", "dia", "cancelado", 1000, "2026-01-05 10:00", "cliente"),
    ])  # fmt: skip
    assert consulta("resumen")[0]["ingreso"] == 0
    assert consulta("resumen")[0]["valor_min"] == 1000


def test_ningun_renglon_desaparece(club, tmp_path):
    club([("A", LUNES, 1, "17:00", "18:00", "dia", "confirmado", 1000), ("B", "??", 1, "x", "y", "z", "w")])
    con = preparar(tmp_path)
    assert con.execute("select count(*) from turnos_revisados").fetchone()[0] == 2
