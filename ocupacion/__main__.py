"""Rehace los datos de ejemplo, las tablas y los gráficos.

python -m ocupacion                        # datos sintéticos
python -m ocupacion --datos mi-carpeta     # otros CSV con el mismo formato: no genera nada
"""

import argparse
from pathlib import Path

from .analisis import consultar_todo, guardar, preparar
from .generador import generar
from .graficos import coma, equilibrio, mapa_ocupacion, rango_de_plata

RAIZ = Path(__file__).resolve().parents[1]


def pesos(monto: int) -> str:
    return f"$ {monto:,}".replace(",", ".")


def main() -> None:
    opciones = argparse.ArgumentParser(description="Ocupación de canchas: qué queda vacío y cuánta plata representa")
    opciones.add_argument("--datos", type=Path, help="carpeta con una exportación propia (ver docs/formato.md)")
    opciones.add_argument("--salida", type=Path, help="carpeta para las tablas y los gráficos")
    args = opciones.parse_args()
    if args.datos and not args.salida:
        opciones.error("con --datos hay que indicar --salida, para no pisar los resultados de ejemplo")
    datos, salida = args.datos or RAIZ / "datos", args.salida or RAIZ / "resultados"
    if not args.datos:
        generar(datos)

    tablas = consultar_todo(preparar(datos))
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, filas in tablas.items():
        if filas:
            guardar(filas, salida / f"{nombre}.csv")

    nota = f"Datos de {args.datos}." if args.datos else "Datos sintéticos: los patrones los puso el generador."
    mapa_ocupacion(tablas["ocupacion_por_hora"], salida / "ocupacion.png", nota)
    rango_de_plata(tablas["valor_por_franja"], salida / "rango.png", nota)
    # El descuento se dibuja para la franja con más horas vacías, si ya tiene turnos que pagan.
    franja = max(tablas["valor_por_franja"], key=lambda f: f["horas_vacias"])
    filas = [f for f in tablas["descuento"] if (f["dia"], f["franja"]) == (franja["dia"], franja["franja"])]
    if filas[0]["ingreso_semanal"] and filas[0]["horas_vacias"]:
        equilibrio(filas, salida / "descuento.png", f"{nota} Supone que nadie se muda desde otro horario.")
    else:
        print("Sin gráfico de descuento: no hay horas vacías o la franja no tiene turnos que paguen")

    r = tablas["resumen"][0]
    print(f"Ocupación: {coma(r['ocupacion'])} % de {r['horas_disponibles']:.0f} horas disponibles")
    print(f"Ingreso por alquiler: {pesos(r['ingreso'])}")
    print(f"Vacío a precio de lista (techo teórico): {pesos(r['valor_techo'])}")
    print(f"Recuperable: entre {pesos(r['valor_min'])} y {pesos(r['valor_max'])}")
    descartados = sum(f["cantidad"] for f in tablas["calidad"] if f["problema"].startswith("descartado"))
    print(f"Renglones de turnos descartados: {descartados} (motivos en calidad.csv)")
    print(f"Tablas y gráficos en {salida}/")


if __name__ == "__main__":
    main()
