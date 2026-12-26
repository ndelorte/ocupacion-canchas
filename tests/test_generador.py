import shutil
from pathlib import Path

import pytest

from ocupacion.analisis import consultar_todo, preparar
from ocupacion.generador import Club, generar, leer

DATOS = Path(__file__).resolve().parents[1] / "datos"


@pytest.fixture(scope="module")
def carpetas(tmp_path_factory):
    """El mismo año dos veces: con los errores de carga y sin ellos."""
    salida = {}
    for nombre in ("sucio", "limpio"):
        carpeta = tmp_path_factory.mktemp(nombre)
        for archivo in ("canchas", "horarios", "luz", "periodo", "tarifas"):
            shutil.copy(DATOS / f"{archivo}.csv", carpeta)
        generar(carpeta, sucio=nombre == "sucio")
        salida[nombre] = carpeta
    return salida


def test_la_semilla_fija_da_los_archivos_del_repo(carpetas):
    for archivo in ("turnos.csv", "cierres.csv"):
        assert (carpetas["sucio"] / archivo).read_bytes() == (DATOS / archivo).read_bytes()


def test_limpiar_devuelve_lo_que_habia_antes_de_ensuciar(carpetas):
    """El generador conoce la verdad: con y sin errores de carga, las tablas tienen que dar igual."""
    sucio, limpio = (consultar_todo(preparar(carpetas[c])) for c in ("sucio", "limpio"))
    assert sucio.pop("calidad") != limpio.pop("calidad")
    assert sucio == limpio


def test_sin_errores_de_carga_no_hay_turnos_pisados_ni_descartes(carpetas):
    calidad = consultar_todo(preparar(carpetas["limpio"]))["calidad"]
    assert all(f["cantidad"] == 0 for f in calidad)


def test_las_tablas_cierran_entre_si(carpetas):
    t = consultar_todo(preparar(carpetas["sucio"]))
    club = Club(DATOS)
    abiertas = sum((club.horarios[d.isoweekday()][1] - club.horarios[d.isoweekday()][0]) / 60 for d in club.dias())
    assert sum(f["horas"] for f in t["horas_por_estado"]) == abiertas * len(club.canchas)

    estados, resumen = {f["estado"]: f for f in t["horas_por_estado"]}, t["resumen"][0]
    canceladas = estados["cancelado sin reventa"]
    assert sum(f["horas_perdidas"] for f in t["cancelaciones"]) == canceladas["horas"]
    assert sum(f["valor_perdido"] for f in t["cancelaciones"]) == canceladas["valor_de_lista_vacio"]
    assert resumen["valor_min"] == canceladas["valor_de_lista_vacio"]
    assert resumen["ingreso"] == estados["ocupado"]["ingreso"]
    for f in t["valor_por_franja"]:
        assert f["valor_min"] <= f["valor_max"] <= f["valor_techo"]


def test_los_datos_no_tienen_nombres():
    assert not {"titular", "cliente", "nombre", "telefono"} & set(leer(DATOS / "turnos.csv")[0])


def test_el_generador_avisa_si_no_tiene_demanda_para_un_horario(tmp_path):
    shutil.copytree(DATOS, tmp_path, dirs_exist_ok=True)
    horarios = tmp_path / "horarios.csv"
    horarios.write_text(horarios.read_text().replace("6,08:00,20:00", "6,08:00,23:00"))
    with pytest.raises(ValueError, match="de 8 a 20 para el día 6"):
        generar(tmp_path)
