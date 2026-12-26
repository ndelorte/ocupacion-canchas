"""Rehace los datos de ejemplo, las tablas y los gráficos.

python -m ocupacion                        # datos sintéticos
python -m ocupacion --datos mi-carpeta     # otros CSV con el mismo formato: no genera nada
"""

import argparse
from pathlib import Path

from .analisis import consultar_todo, guardar, preparar
from .generador import generar
from .graficos import equilibrio, mapa_ocupacion, rango_de_plata

RAIZ = Path(__file__).resolve().parents[1]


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
    # La franja más vacía de lunes a viernes: la de más horas por semana para probar un descuento.
    floja = min(tablas["valor_por_franja"], key=lambda f: (f["dia"] != "Lunes a viernes", f["ocupacion"]))
    de_la_franja = [f for f in tablas["descuento"] if (f["dia"], f["franja"]) == (floja["dia"], floja["franja"])]
    equilibrio(de_la_franja, salida / "descuento.png", f"{nota} Supone que nadie se muda desde otro horario.")

    r = tablas["resumen"][0]
    print(f"Ocupación: {r['ocupacion']} % de {r['horas_disponibles']:.0f} horas disponibles")
    print(f"Ingreso por alquiler: $ {r['ingreso']:,}")
    print(f"Vacío a precio de lista (techo teórico): $ {r['valor_techo']:,}")
    print(f"Recuperable: entre $ {r['valor_min']:,} y $ {r['valor_max']:,}")
    print(f"Tablas y gráficos en {salida}/")


if __name__ == "__main__":
    main()
