-- ¿Cuántas horas nuevas por semana hacen falta para que un descuento no haga perder plata?
--   Se pierde:            descuento × lo que ya pagan los turnos del día y fijos de la franja.
--   Se gana por hora:     tarifa × (1 − descuento), menos la tarifa que se deja de cobrar en otro
--                         horario por la parte de esas horas que solo se mudó.
with franja as (
    select
        dia_orden,
        dia,
        franja_orden,
        franja,
        count(distinct semana) as semanas,
        coalesce(sum(ingreso) filter (where tipo in ('dia', 'fijo')), 0) / semanas as ingreso_semanal,
        count(*) filter (where vacio) / 2 / semanas as horas_vacias,
        avg(tarifa_hora) filter (where vacio) as tarifa
    from bloques
    group by dia_orden, dia, franja_orden, franja
),

alcanzable as (
    select
        dia,
        franja,
        avg(horas_max) as horas_max,
        avg(horas_faltantes) as horas_max_sin_canceladas
    from recuperable_semanal
    group by dia, franja
)

select
    f.dia,
    f.franja,
    d.descuento,
    m.mudados,
    round(f.ingreso_semanal)::bigint as ingreso_semanal,
    round(f.tarifa)::bigint as tarifa,
    round(f.horas_vacias, 1) as horas_vacias,
    round(a.horas_max, 1) as horas_max,
    round(a.horas_max_sin_canceladas, 1) as horas_max_sin_canceladas,
    round(
        d.descuento * f.ingreso_semanal
        -- Si 1 − descuento − mudados no es positivo, cada hora nueva resta: nunca empata.
        / (f.tarifa * nullif(greatest(1 - d.descuento - m.mudados, 0), 0)), 1
    ) as horas_para_empatar,
    round(100 * horas_para_empatar / nullif(f.horas_vacias, 0), 1) as porcentaje_de_lo_vacio,
    -- Cuánto cambia el ingreso semanal si el descuento trae justo lo que falta para la semana buena.
    round(
        a.horas_max_sin_canceladas * f.tarifa * (1 - d.descuento - m.mudados)
        - d.descuento * f.ingreso_semanal
    )::bigint as resultado_semana_buena
from franja as f
inner join alcanzable as a on f.dia = a.dia and f.franja = a.franja
cross join descuentos as d
cross join mudanzas as m
order by f.dia_orden, f.franja_orden, d.descuento, m.mudados;
