# ¿Cuánta plata representan las canchas vacías?

Análisis en SQL (DuckDB) de un año de turnos de un club de tenis de ejemplo: qué horarios quedan vacíos, qué parte de esa plata se podría recuperar y cuándo conviene un descuento.

> **Los datos son sintéticos.** Los turnos los inventa un generador y los precios son de ejemplo. Los patrones (mediodía flojo, noche llena, cuánto se cancela) los puse yo, a partir de mi experiencia como dueño de un club: **no son un hallazgo**. Lo que muestra este proyecto es el método, que serviría igual con una exportación real.

**Resultado para el club de ejemplo:** las canchas se ocupan el 53,6 % de las horas disponibles. Todo lo vacío, a precio de lista, suma $ 93,8 millones en el año, pero ese número no sirve para decidir. Con los supuestos de este análisis, lo que se podría recuperar está **entre $ 7,3 y $ 14,5 millones**, del 6,7 % al 13,3 % de lo que hoy ingresa por alquiler, y no es plata asegurada: los dos extremos son optimistas.

![Valor de las horas vacías por franja](resultados/rango.png)

## Qué horarios quedan vacíos

![Ocupación por día y hora](resultados/ocupacion.png)

Las franjas más vacías son domingo desde las 18 (27,0 % de ocupación) y el mediodía de lunes a viernes, de 12 a 15 (28,9 %). La más llena de lunes a viernes es la noche, con 72,7 %. El mediodía de semana pesa mucho más: deja 40 horas vacías por semana, contra 5,5 del domingo desde las 18. El análisis encuentra lo que el generador puso; con datos reales, este mapa sería la primera respuesta.

## Cuánta plata representan

| | Horas | Valor en el año | Qué significa |
|---|---|---|---|
| Techo teórico | 8.760 | $ 93,8 M | Todo lo vacío a precio de lista. **No es plata perdida:** nadie llena todas las canchas todo el día |
| Extremo alto | 1.335 | $ 14,5 M | Se recupera lo cancelado y, además, cada franja llega todas las semanas a la ocupación de sus semanas buenas |
| Extremo bajo | 667 | $ 7,3 M | Solo las horas que alguien reservó, canceló y nadie volvió a tomar |

La **semana buena** de una franja es la que supera a tres de cada cuatro semanas de esa misma franja (percentil 75). Es una vara que el club ya alcanzó, no un ideal.

Por qué los dos son optimistas: del extremo bajo, una parte no se recupera ni avisando antes, y quien canceló pudo haber jugado otro día. El alto supone que una semana buena se puede repetir todo el año, cuando a veces fue por el clima, la época o el azar; eso pesa más en las franjas de sábado y domingo, que tienen pocas horas.

## Cancelaciones

| Aviso | Horas canceladas | Se revendieron | Horas perdidas | Valor perdido | Si se revendieran como las del renglón siguiente |
|---|---|---|---|---|---|
| Menos de 24 h | 453 | 18,7 % | 368,5 | $ 4,1 M | 79 h más, $ 0,9 M |
| De 24 a 72 h | 330 | 36,1 % | 211 | $ 2,3 M | 50 h más, $ 0,5 M |
| 72 h o más | 179,5 | 51,3 % | 87,5 | $ 0,9 M | |

No incluye lo que canceló la lluvia. Que el aviso corto se revenda menos también es un supuesto del generador; lo que el análisis agrega es cuánto pesa.

## Cuándo conviene un descuento

Un descuento también lo pagan los que ya jugaban a precio lleno. Primero hay que recuperar eso:

![Punto de equilibrio del descuento](resultados/descuento.png)

El gráfico muestra la franja con más horas vacías. Horas nuevas por semana para empatar, de lunes a viernes y con 20 % de descuento:

| Franja | Si todas son de clientes nuevos | Si 3 de cada 10 son de gente que se mudó de horario | Para llegar a la semana buena | De esas, sin contar lo cancelado |
|---|---|---|---|---|
| Mañana | 9,8 | 15,7 | 4,5 | 1,5 |
| Mediodía | 4,1 | 6,5 | 3,6 | 2,2 |
| Tarde | 4,9 | 7,9 | 3,8 | 1,7 |
| Noche | 16,1 | 25,8 | 5,0 | 1,7 |

Las dos últimas columnas son lo que falta, en promedio, para que la franja repita sus semanas buenas. Con 20 % no alcanza en ninguna, ni siquiera contando lo cancelado.

Con 10 % algunas franjas empatan, pero la ganancia es chica. Así cambiaría el ingreso semanal si el descuento trajera justo lo que falta para la semana buena, sin contar lo cancelado:

| Franja | Si todas son de clientes nuevos | Si 3 de cada 10 se mudaron de horario |
|---|---|---|
| Domingo, desde las 18 | +$ 6.500 | +$ 3.500 |
| Sábado, tarde | +$ 4.000 | +$ 1.200 |
| Domingo, mediodía | +$ 3.300 | +$ 1.000 |
| Lunes a viernes, mediodía | +$ 3.200 | −$ 3.300 |

En las demás, el resultado va de +$ 1.300 a una pérdida. Todas las combinaciones están en [`resultados/descuento.csv`](resultados/descuento.csv).

## Recomendación para el dueño de este club de ejemplo

1. **Empezar por las cancelaciones.** Pedir 24 horas de aviso y tener una lista de espera para ofrecer la hora que se libera. Si lo cancelado a último momento se revendiera como lo que se avisa entre 24 y 72 horas antes, serían unos $ 0,9 millones más por año, sin bajar ningún precio.
2. **No hacer un descuento general.** A la noche, un 20 % obligaría a llenar el 62 % de lo que queda vacío solo para empatar.
3. **Si igual se quiere probar uno, que sea del 10 % y el domingo desde las 18.** Es la franja más vacía y, en estos datos, la de mejor resultado; y como hoy entra poca plata en ese horario, si sale mal se pierde poco: hasta unos $ 2.500 por semana si nadie se muda desde otro horario. El mediodía de lunes a viernes tiene más lugar para crecer, pero su margen depende de que no haya mudanzas.
4. **Medirlo con el ingreso total del club,** no solo con el de esa franja, porque ahí se ven las mudanzas, y contra las mismas semanas del año anterior. En 8 semanas saldría un indicio, no una prueba: son pocas horas y varían mucho de una semana a otra.

## Definiciones

La unidad es la **media hora de una cancha**. Con el club abierto, cada una cae en un solo estado, así que las horas siempre cierran:

| Estado | Horas | ¿Disponible? |
|---|---|---|
| Ocupado (turno del día, fijo o clase) | 10.127 | Sí |
| Sin reserva | 8.093 | Sí, vacío |
| Cancelado sin reventa | 667 | Sí, vacío |
| Lluvia (cierra todas las canchas) | 1.126 | No |
| Torneo | 531 | No |
| Mantenimiento | 48 | No |

- **Hora disponible:** el club está abierto y la cancha se podía alquilar.
- **Ocupación:** horas ocupadas sobre horas disponibles.
- **Turno que frenó la lluvia:** no cuenta. Si empezaba antes de que lloviera, esa parte queda como «sin reserva».
- **Torneos:** se cobran por inscripción, no por hora. No cuentan como vacíos ni como ocupados.
- **Clases:** ocupan la cancha. Las particulares pagan una tarifa propia; las grupales se cobran por alumno, así que ese ingreso no está incluido.
- **Ingreso:** lo que se cobra por usar la cancha en turnos del día, fijos y clases particulares.
- **Valor de una hora vacía:** la tarifa de lista de ese horario, con o sin luz.

## Supuestos

| Qué | Valor | Dónde se cambia |
|---|---|---|
| Precio por hora | $ 10.000 sin luz, $ 14.000 con luz, $ 8.000 clase particular (inventados) | `datos/tarifas.csv` |
| Hora en que se prende la luz | De 17:30 a 20:00 según el mes | `datos/luz.csv` |
| Club | 4 canchas; lunes a viernes de 8 a 23, sábado y domingo de 8 a 20 (el generador no admite horarios más amplios) | `datos/canchas.csv`, `datos/horarios.csv` |
| Demanda, cancelaciones y reventa | Ver las constantes del principio | `ocupacion/generador.py` |
| Franjas, semana buena, descuentos y mudanzas | Ver el archivo | `sql/modelo/1_supuestos.sql` |

En la cuenta del descuento, además: alcanza a todos los turnos del día y fijos de la franja, y quien se muda pagaba la misma tarifa. Si viene de la noche, que es más cara, hacen falta más horas para empatar.

## Cómo correrlo

Hace falta Python 3.11 o superior.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ocupacion
```

El último comando rehace los datos, las tablas y los gráficos en unos segundos. Para los tests y el lint:

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/sqlfluff lint sql
```

El análisis también acepta una exportación propia, con el formato de [`docs/formato.md`](docs/formato.md):

```bash
.venv/bin/python -m ocupacion --datos datos-privados --salida datos-privados/resultados
```

Todavía no se probó con datos reales.

## Estructura

```
datos/            turnos y cierres generados; canchas, horarios, período, tarifas y luz escritos a mano
sql/modelo/       supuestos → limpieza → bloques de media hora → plata recuperable
sql/consultas/    una consulta por pregunta; cada una genera un CSV en resultados/
ocupacion/        generador, carga en DuckDB y gráficos
tests/            casos chicos calculados a mano y pruebas sobre el año completo
```

Para leer el SQL conviene empezar por [`3_bloques.sql`](sql/modelo/3_bloques.sql) y seguir por [`4_recuperable.sql`](sql/modelo/4_recuperable.sql).

## Decisiones técnicas

- **DuckDB:** lee los CSV y corre SQL analítico sin servidor, así que todo se rehace con un comando. Python solo genera los datos y dibuja: las cuentas del análisis están en SQL.
- **Una tabla de medias horas en lugar de sumar turnos:** así un turno que cruza dos franjas, una lluvia a mitad de turno o dos reservas pisadas se resuelven igual, y nada se cuenta dos veces.
- **Los datos vienen sucios a propósito:** fechas en dos formatos, renglones repetidos, precios vacíos o con un cero de más, reservas superpuestas y turnos que la lluvia frenó pero nadie canceló. Lo descartado queda con su motivo en [`resultados/calidad.csv`](resultados/calidad.csv).
- **Dos clases de tests:** casos chicos con el resultado calculado a mano, y el año completo con y sin errores de carga, que tiene que dar las mismas tablas.

## Qué aprendí

- **Vacío no es perdido.** Multiplicar las horas vacías por el precio da un número enorme que no sirve para decidir. Hace falta un rango con supuestos a la vista.
- **Definir antes de contar.** Hasta no decidir qué es una hora disponible y qué hacer con la lluvia, los torneos y lo cancelado, el porcentaje de ocupación no significa nada.
- **Un descuento también cuesta.** Lo pagan los que ya jugaban: un 20 % al mediodía necesita 4,1 horas nuevas por semana solo para empatar.

## Cómo se hizo

Proyecto de Nicolas Delorte, estudiante de Ingeniería en Sistemas (UTN FRBA) y dueño de un club de tenis. Se programó con asistencia de IA (Claude Code), como muestran los coautores de los commits. Las reglas de los turnos salen de mi [sistema de turnos](https://github.com/ndelorte/turnos-club-tenis).

## Licencia

[MIT](LICENSE).
