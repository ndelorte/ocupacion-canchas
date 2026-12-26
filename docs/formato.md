# Formato de los datos

Para analizar otra exportación hay que armar una carpeta con estos siete CSV (UTF-8, separados por comas, con encabezado). `datos/` sirve de ejemplo. La carpeta `datos-privados/` está ignorada por git: los datos reales van ahí.

**No hacen falta nombres, teléfonos ni notas de los clientes.** Conviene no exportarlos.

## `turnos.csv`

| Columna | Contenido |
|---|---|
| `id` | Identificador del turno. Si se repite, queda el renglón con la cancelación más nueva |
| `fecha` | `AAAA-MM-DD` o `DD/MM/AAAA` |
| `cancha` | Número, solo o dentro de un texto (`2`, `Cancha 2`) |
| `desde`, `hasta` | `HH:MM`, en punto o y media, el mismo día. No admite `24:00` |
| `tipo` | `dia`, `fijo`, `clase_particular`, `clase_grupal` o `torneo` |
| `estado` | `confirmado`, `cancelado` o `liberado` (un fijo que se suelta por una fecha) |
| `precio` | Precio total del turno en pesos enteros, sin centavos. Vacío: vale la tarifa de lista |
| `cancelado_el` | `AAAA-MM-DD HH:MM`, o vacío |
| `motivo_cancelacion` | `lluvia` para lo que frenó el clima; cualquier otro valor cuenta como decisión del cliente |

Los turnos que el club anuló o que se dieron de baja al editar una serie no son cancelaciones de clientes: hay que sacarlos antes.

## Los demás

| Archivo | Columnas |
|---|---|
| `cierres.csv` | `fecha` (`AAAA-MM-DD`), `cancha` (vacía = todas), `desde`, `hasta`, `motivo` (`lluvia` o `mantenimiento`) |
| `canchas.csv` | `numero` |
| `horarios.csv` | `dia_semana` (1 = lunes, 7 = domingo), `abre`, `cierra`. Un día sin renglón está cerrado |
| `tarifas.csv` | `concepto` (`sin_luz`, `con_luz`, `clase_particular`), `precio_hora` |
| `luz.csv` | `mes` (1 a 12), `desde`: hora desde la que se cobra con luz |
| `periodo.csv` | `desde`, `hasta`: conviene que sean semanas completas, de lunes a domingo |

## Límites

- Hay una sola tarifa para todo el período. Con precios que cambiaron en el año, las horas vacías quedarían valuadas a la tarifa que se cargue, y un precio de más de tres veces esa tarifa se tomaría como error.
- Los errores que se reconocen son los de `resultados/calidad.csv`. Una exportación real puede traer otros.
