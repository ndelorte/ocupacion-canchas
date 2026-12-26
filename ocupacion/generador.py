"""Inventa un año de turnos de un club de ejemplo. Misma semilla, mismos archivos.

Los patrones (qué franjas se llenan, cuánto se cancela, cuánto se revende) están escritos acá
abajo: el análisis los tiene que encontrar, pero no son un hallazgo sobre ningún club real.
"""

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEMILLA = 2026

# Probabilidad de que alguien pida una cancha libre, por hora de inicio desde las 8. Se prueba cada
# media hora, así que la ocupación resultante es más alta que estos números. SUPUESTO.
DEMANDA_SEMANA = [0.30, 0.45, 0.45, 0.35, 0.14, 0.10, 0.10, 0.20, 0.28, 0.38, 0.75, 0.88, 0.88, 0.72, 0.40]
DEMANDA_SABADO = [0.45, 0.75, 0.80, 0.70, 0.25, 0.15, 0.15, 0.22, 0.45, 0.50, 0.45, 0.35]
DEMANDA_DOMINGO = [0.45, 0.70, 0.75, 0.60, 0.25, 0.18, 0.18, 0.20, 0.25, 0.25, 0.20, 0.15]
DEMANDA = [DEMANDA_SEMANA] * 5 + [DEMANDA_SABADO, DEMANDA_DOMINGO]
# Enero (vacaciones) y pleno invierno aflojan. SUPUESTO.
TEMPORADA = [0.80, 0.95, 1.10, 1.10, 1.00, 0.85, 0.80, 0.95, 1.05, 1.10, 1.10, 1.00]

# Antelación de la cancelación: peso, horas mínimas y máximas, y cuánto baja la demanda de
# siempre cuando hay que revender esa hora con tan poco aviso. SUPUESTO.
CANCELACIONES = [(0.45, 1, 24, 0.35), (0.35, 24, 72, 0.8), (0.20, 72, 240, 1.0)]
PROB_CANCELAR = 0.09

COLUMNAS = [
    "id", "fecha", "cancha", "desde", "hasta", "tipo", "estado", "precio", "cancelado_el", "motivo_cancelacion",
]  # fmt: skip


def a_minutos(hora: str) -> int:
    return int(hora[:2]) * 60 + int(hora[3:])


def a_hora(minutos: int) -> str:
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def leer(archivo: Path) -> list[dict]:
    with archivo.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir(archivo: Path, columnas: list[str], filas: list[dict]) -> None:
    with archivo.open("w", encoding="utf-8", newline="") as f:
        salida = csv.DictWriter(f, columnas, lineterminator="\n")
        salida.writeheader()
        salida.writerows(filas)


class Club:
    """Horarios, tarifas y canchas: los lee de la misma carpeta que después usa el análisis."""

    def __init__(self, carpeta: Path):
        self.canchas = [int(f["numero"]) for f in leer(carpeta / "canchas.csv")]
        periodo = leer(carpeta / "periodo.csv")[0]
        self.desde, self.hasta = date.fromisoformat(periodo["desde"]), date.fromisoformat(periodo["hasta"])
        self.horarios = {
            int(f["dia_semana"]): (a_minutos(f["abre"]), a_minutos(f["cierra"])) for f in leer(carpeta / "horarios.csv")
        }
        for dia, (abre, cierra) in self.horarios.items():
            ultima = 8 + len(DEMANDA[dia - 1])
            if abre < 480 or cierra > ultima * 60:
                raise ValueError(f"El generador solo tiene demanda de 8 a {ultima} para el día {dia}")
        self.tarifas = {f["concepto"]: int(f["precio_hora"]) for f in leer(carpeta / "tarifas.csv")}
        self.luz = {int(f["mes"]): a_minutos(f["desde"]) for f in leer(carpeta / "luz.csv")}

    def dias(self) -> list[date]:
        return [self.desde + timedelta(n) for n in range((self.hasta - self.desde).days + 1)]

    def precio(self, tipo: str, dia: date, desde: int, hasta: int) -> int:
        """Precio de lista, por medias horas. Clases grupales y torneos no pagan cancha."""
        if tipo not in ("fijo", "dia", "clase_particular"):
            return 0
        total = 0
        for minuto in range(desde, hasta, 30):
            luz = "con_luz" if minuto >= self.luz[dia.month] else "sin_luz"
            total += self.tarifas["clase_particular" if tipo == "clase_particular" else luz]
        return total // 2


def generar_cierres(club: Club, azar: random.Random) -> list[dict]:
    """Lluvia (cierra todas las canchas) y mantenimiento (media jornada de una cancha por mes)."""
    cierres = []
    for dia in club.dias():
        abre, cierra = club.horarios[dia.isoweekday()]
        if azar.random() < 0.15:
            desde = abre + 30 * int(azar.random() * 20)
            hasta = min(cierra, desde + 60 * (2 + int(azar.random() * 8)))
            cierres.append({"fecha": dia, "cancha": "", "desde": desde, "hasta": hasta, "motivo": "lluvia"})
        if dia.day == 10:
            cancha = club.canchas[dia.month % len(club.canchas)]
            cierres.append(
                {"fecha": dia, "cancha": cancha, "desde": abre, "hasta": abre + 240, "motivo": "mantenimiento"}
            )
    return cierres


class Agenda:
    """Turnos confirmados que nunca se pisan entre sí."""

    def __init__(self, club: Club, cierres: list[dict]):
        self.club, self.turnos = club, []
        self.tomados: set[tuple] = set()
        self.lluvia: set[tuple] = set()
        for c in cierres:
            for minuto in range(c["desde"], c["hasta"], 30):
                if c["motivo"] == "lluvia":
                    self.lluvia.update((c["fecha"], cancha, minuto) for cancha in club.canchas)
                else:
                    self.tomados.add((c["fecha"], c["cancha"], minuto))

    def ocupar(self, dia: date, cancha: int, desde: int, minutos: int, tipo: str) -> dict | None:
        abre, cierra = self.club.horarios[dia.isoweekday()]
        bloques = {(dia, cancha, m) for m in range(desde, desde + minutos, 30)}
        if desde < abre or desde + minutos > cierra or bloques & self.tomados:
            return None
        self.tomados |= bloques
        turno = {
            "fecha": dia, "cancha": cancha, "desde": desde, "hasta": desde + minutos, "tipo": tipo,
            "estado": "confirmado", "precio": self.club.precio(tipo, dia, desde, desde + minutos),
            "cancelado_el": None, "motivo_cancelacion": "", "bloques": bloques,
        }  # fmt: skip
        self.turnos.append(turno)
        return turno

    def cancelar(self, turno: dict, motivo: str, horas_antes: float) -> None:
        inicio = datetime.combine(turno["fecha"], datetime.min.time()) + timedelta(minutes=turno["desde"])
        turno["estado"] = "liberado" if turno["tipo"] == "fijo" and motivo == "cliente" else "cancelado"
        turno["cancelado_el"] = inicio - timedelta(minutes=round(horas_antes * 60))
        turno["motivo_cancelacion"] = motivo
        self.tomados -= turno["bloques"]


def demanda(dia: date, minuto: int) -> float:
    return DEMANDA[dia.weekday()][minuto // 60 - 8] * TEMPORADA[dia.month - 1]


def generar_turnos(club: Club, cierres: list[dict], azar: random.Random) -> list[dict]:
    agenda = Agenda(club, cierres)
    dias = club.dias()

    # Un torneo por mes: segundo sábado y domingo, tres canchas.
    for dia in dias:
        if dia.weekday() >= 5 and 8 <= (dia - timedelta(dia.weekday() - 5)).day <= 14:
            for cancha in club.canchas[:3]:
                for desde in range(540, 1080 if dia.weekday() == 5 else 900, 90):
                    agenda.ocupar(dia, cancha, desde, 90, "torneo")

    # Clases y turnos fijos: misma cancha, día y hora todas las semanas.
    series = [(d, 1, h, 90, "clase_grupal") for d, h in ((0, 1080), (2, 1080), (1, 1020), (3, 1020), (5, 540))]
    for d in range(5):
        for minuto in (540, 600, 960, 1020):
            if azar.random() < 0.6:
                series.append((d, 4, minuto, 60, "clase_particular"))
    for d in range(7):
        for minuto in range(480, 1320 if d < 5 else 1140, 60):
            for cancha in club.canchas:
                if azar.random() < DEMANDA[d][minuto // 60 - 8] * 0.35:
                    series.append((d, cancha, minuto, 90 if azar.random() < 0.4 else 60, "fijo"))
    for d, cancha, desde, minutos, tipo in series:
        for dia in dias:
            if dia.weekday() == d:
                agenda.ocupar(dia, cancha, desde, minutos, tipo)

    # Turnos del día: se recorre cada cancha y, si está libre, alguien la pide o no.
    # La tarde de lunes a viernes varía mucho de una semana a otra.
    animo_tarde = {}
    for dia in dias:
        semana = dia - timedelta(dia.weekday())
        animo = animo_tarde.setdefault(semana, 0.5 + azar.random())
        abre, cierra = club.horarios[dia.isoweekday()]
        for cancha in club.canchas:
            minuto = abre
            while minuto < cierra:
                factor = animo if dia.weekday() < 5 and 900 <= minuto < 1080 else 1
                minutos = 90 if azar.random() < 0.35 else 60
                pedido = azar.random() < demanda(dia, minuto) * factor
                minuto += minutos if pedido and agenda.ocupar(dia, cancha, minuto, minutos, "dia") else 30

    # Cancelaciones de clientes: algunas horas las toma otro.
    for turno in list(agenda.turnos):
        if turno["tipo"] in ("torneo", "clase_grupal") or azar.random() >= PROB_CANCELAR:
            continue
        _, minimo, maximo, reventa = azar.choices(CANCELACIONES, weights=[c[0] for c in CANCELACIONES])[0]
        agenda.cancelar(turno, "cliente", minimo + (maximo - minimo) * azar.random())
        if azar.random() < demanda(turno["fecha"], turno["desde"]) * reventa:
            agenda.ocupar(turno["fecha"], turno["cancha"], turno["desde"], turno["hasta"] - turno["desde"], "dia")

    # La lluvia cancela lo que estaba reservado en ese horario.
    for turno in agenda.turnos:
        if turno["estado"] == "confirmado" and turno["bloques"] & agenda.lluvia:
            agenda.cancelar(turno, "lluvia", 1)

    turnos = sorted(agenda.turnos, key=lambda t: (t["fecha"], t["desde"], t["cancha"], t["cancelado_el"] is None))
    return [
        {
            **{k: v for k, v in t.items() if k in COLUMNAS},
            "id": f"T{n:05d}",
            "desde": a_hora(t["desde"]),
            "hasta": a_hora(t["hasta"]),
            "cancelado_el": t["cancelado_el"].strftime("%Y-%m-%d %H:%M") if t["cancelado_el"] else "",
            "llovido": t["bloques"] <= agenda.lluvia,
        }
        for n, t in enumerate(turnos, 1)
    ]


def ensuciar(turnos: list[dict], club: Club, azar: random.Random) -> list[dict]:
    """Agrega errores típicos de una planilla. Limpiarlos bien tiene que devolver los turnos originales."""
    filas = []
    for original in turnos:
        t = dict(original)
        dia: date = t["fecha"]
        t["fecha"] = dia.strftime("%d/%m/%Y") if azar.random() < 0.05 else dia.isoformat()
        if azar.random() < 0.05:
            t["cancha"] = f"Cancha {t['cancha']}"
        if azar.random() < 0.08:
            escrito = t["tipo"].replace("_", " ").replace("dia", "día")
            t["tipo"] = azar.choice([escrito.capitalize(), escrito.upper(), f" {escrito}"])
        if t["precio"]:
            sorteo = azar.random()
            if sorteo < 0.02:
                t["precio"] = ""
            elif sorteo < 0.025:
                t["precio"] *= 10
            elif sorteo < 0.06:
                t["precio"] = f"$ {t['precio']:,}".replace(",", ".")
        # Llovió y nadie canceló el turno en el sistema.
        if t["motivo_cancelacion"] == "lluvia" and t["llovido"] and azar.random() < 0.15:
            t.update(estado="confirmado", cancelado_el="", motivo_cancelacion="")
        filas.append(t)
        if azar.random() < 0.01:
            filas.append(dict(t))  # renglón repetido

    siguiente = len(turnos) + 1
    confirmados = [t for t in turnos if t["estado"] == "confirmado"]
    for _ in range(12):  # dos reservas para la misma cancha y hora
        base = confirmados[int(azar.random() * len(confirmados))]
        filas.append({**base, "id": f"T{siguiente:05d}", "tipo": "dia", "fecha": base["fecha"].isoformat()})
        siguiente += 1
    malos = [
        {"fecha": "2026-02-30"}, {"fecha": "a confirmar"}, {"fecha": "2062-05-12"}, {"cancha": 7}, {"cancha": ""},
        {"desde": "20:00", "hasta": "19:00"}, {"desde": "06:00", "hasta": "07:00"}, {"desde": "", "hasta": ""},
        {"desde": "10:10", "hasta": "11:10"}, {"tipo": "prueba"}, {"estado": "???"},
    ]  # fmt: skip
    for cambio in malos:
        base = confirmados[int(azar.random() * len(confirmados))]
        filas.append({**base, "id": f"T{siguiente:05d}", "fecha": base["fecha"].isoformat(), **cambio})
        siguiente += 1
    return filas


def generar(carpeta: Path, sucio: bool = True) -> None:
    """Escribe turnos.csv y cierres.csv en la carpeta, que ya tiene los datos fijos del club."""
    club, azar = Club(carpeta), random.Random(SEMILLA)
    cierres = generar_cierres(club, azar)
    turnos = generar_turnos(club, cierres, azar)
    if sucio:
        turnos = ensuciar(turnos, club, azar)
    escribir(carpeta / "turnos.csv", COLUMNAS, [{c: t[c] for c in COLUMNAS} for t in turnos])
    escribir(
        carpeta / "cierres.csv",
        ["fecha", "cancha", "desde", "hasta", "motivo"],
        [{**c, "desde": a_hora(c["desde"]), "hasta": a_hora(c["hasta"])} for c in cierres],
    )
