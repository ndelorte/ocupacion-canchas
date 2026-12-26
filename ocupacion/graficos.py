"""Los tres gráficos del README. Las cifras vienen del SQL; acá solo se trazan las rectas del descuento."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

TINTA, TINTA_2, GRILLA, EJE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
AZUL, GRIS = "#257de0", "#d9d9d9"
RAMPA = LinearSegmentedColormap.from_list("azul", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
DESCUENTOS = {0.10: "#84b9f3", 0.20: "#257de0", 0.30: "#0e3d7e"}
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

plt.rcParams.update({
    "font.size": 11, "text.color": TINTA, "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2, "ytick.color": TINTA,
    "axes.edgecolor": EJE, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.titlelocation": "left", "axes.titlesize": 12,
})  # fmt: skip


def coma(x: float, decimales: int = 1) -> str:
    return f"{x:.{decimales}f}".replace(".", ",").replace("-", "−")


def terminar(figura, archivo: Path, nota: str) -> None:
    figura.text(0.01, 0.01, nota, color=TINTA_2, fontsize=9)
    figura.tight_layout(rect=(0, 0.05, 1, 1))
    figura.savefig(archivo, dpi=160, facecolor="white", metadata={"Software": None})
    plt.close(figura)


def mapa_ocupacion(filas: list[dict], archivo: Path, nota: str) -> None:
    horas = sorted({f["hora"] for f in filas})
    valores = {(f["dia_semana"], f["hora"]): f["ocupacion"] for f in filas}
    nada = float("nan")
    tabla = [[valores.get((d, h)) if valores.get((d, h)) is not None else nada for h in horas] for d in range(1, 8)]
    figura, eje = plt.subplots(figsize=(10, 4.2))
    imagen = eje.pcolormesh(tabla, cmap=RAMPA, vmin=0, vmax=100, edgecolors="white", linewidth=2)
    eje.invert_yaxis()
    eje.set_xticks([i + 0.5 for i in range(len(horas))], [f"{h}" for h in horas])
    eje.set_yticks([i + 0.5 for i in range(7)], DIAS)
    eje.tick_params(length=0)
    eje.spines["bottom"].set_visible(False)
    eje.set_xlabel("Hora")
    eje.set_title("Ocupación de las horas disponibles, por día y hora")
    barra = figura.colorbar(imagen, ax=eje, ticks=[0, 25, 50, 75, 100], pad=0.02)
    barra.ax.set_yticklabels(["0 %", "25 %", "50 %", "75 %", "100 %"])
    barra.outline.set_visible(False)
    barra.ax.tick_params(length=0)
    terminar(figura, archivo, nota)


def rango_de_plata(filas: list[dict], archivo: Path, nota: str) -> None:
    filas = filas[::-1]
    y = range(len(filas))
    techo = [f["valor_techo"] / 1e6 for f in filas]
    minimo, maximo = ([f[c] / 1e6 for f in filas] for c in ("valor_min", "valor_max"))
    figura, eje = plt.subplots(figsize=(10, 5.4))
    eje.barh(y, techo, color=GRIS, height=0.55, label="Techo: todo lo vacío a precio de lista")
    eje.hlines(y, minimo, maximo, color=AZUL, linewidth=5, label="Recuperable: del extremo bajo al alto")
    for i, (bajo, alto, tope) in enumerate(zip(minimo, maximo, techo, strict=True)):
        eje.text(tope + 0.25, i, f"{coma(bajo)} a {coma(alto)}  de  {coma(tope)}", va="center", fontsize=10)
    eje.set_yticks(list(y), [f"{f['dia']}, {f['franja'][0].lower()}{f['franja'][1:]}" for f in filas])
    eje.tick_params(axis="y", length=0)
    eje.set_xlim(0, max(techo) * 1.28)
    eje.xaxis.grid(True, color=GRILLA, linewidth=0.8)
    eje.set_axisbelow(True)
    eje.set_xlabel("Millones de pesos en el año (precios de ejemplo)")
    eje.set_title("Valor de las horas vacías: techo teórico y parte recuperable")
    eje.legend(frameon=False, loc="lower right", labelcolor=TINTA_2)
    terminar(figura, archivo, nota)


def equilibrio(filas: list[dict], archivo: Path, nota: str) -> None:
    """Una franja, sin mudanzas: resultado semanal según cuántas horas nuevas trae el descuento."""
    filas = [f for f in filas if f["mudados"] == 0]
    tope = max(f["horas_para_empatar"] for f in filas) * 1.25
    figura, eje = plt.subplots(figsize=(10, 4.6))
    eje.axhline(0, color=TINTA_2, linewidth=1)
    for f in filas:
        d = float(f["descuento"])
        pierde, gana = d * f["ingreso_semanal"] / 1000, (1 - d) * f["tarifa"] / 1000
        eje.plot([0, tope], [-pierde, tope * gana - pierde], color=DESCUENTOS.get(d, AZUL), linewidth=2)
        eje.plot(pierde / gana, 0, "o", color=DESCUENTOS.get(d, AZUL), markersize=9, markeredgecolor="white")
        eje.text(tope * 1.01, tope * gana - pierde, f"{d * 100:.0f} % de descuento", va="center")
        eje.annotate(
            f"{coma(f['horas_para_empatar'])} h", (pierde / gana, 0), (-6, 8),
            textcoords="offset points", ha="right", fontsize=10,
        )  # fmt: skip
    buena = filas[0]["horas_max_sin_canceladas"]
    eje.axvline(buena, color=TINTA_2, linewidth=1, linestyle=(0, (4, 3)))
    eje.text(
        buena + tope * 0.01, eje.get_ylim()[0], f"Falta para la semana buena, sin contar lo cancelado: {coma(buena)} h",
        color=TINTA_2, va="bottom", fontsize=10,
    )  # fmt: skip
    eje.set_xlim(0, tope)
    eje.yaxis.grid(True, color=GRILLA, linewidth=0.8)
    eje.set_axisbelow(True)
    eje.tick_params(axis="y", length=0)
    eje.yaxis.set_major_formatter(lambda v, _: coma(v, 0))
    eje.set_xlabel("Horas nuevas por semana que trae el descuento")
    eje.set_ylabel("Miles de pesos por semana")
    eje.set_title(f"{filas[0]['dia']}, {filas[0]['franja'].lower()}: cuánto cambia el ingreso con un descuento")
    terminar(figura, archivo, nota)
