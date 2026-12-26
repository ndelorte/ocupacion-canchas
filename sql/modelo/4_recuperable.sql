-- Cuánto se podría recuperar en cada franja y semana.
--   Mínimo: las horas que alguien reservó, canceló y nadie volvió a tomar.
--   Máximo: además, que la franja llegue a la ocupación de sus semanas buenas.

create or replace table recuperable_semanal as
with por_semana as (
    select
        dia_orden,
        dia,
        franja_orden,
        franja,
        semana,
        count(*) filter (where disponible) / 2 as horas_disponibles,
        count(*) filter (where estado = 'ocupado') / 2 as horas_ocupadas,
        count(*) filter (where vacio) / 2 as horas_vacias,
        count(*) filter (where estado = 'cancelado sin reventa') / 2 as horas_canceladas,
        coalesce(sum(tarifa_hora / 2) filter (where vacio), 0) as valor_vacias,
        coalesce(sum(tarifa_hora / 2) filter (where estado = 'cancelado sin reventa'), 0) as valor_canceladas,
        avg(tarifa_hora) filter (where estado = 'sin reserva') as tarifa_sin_reserva
    from bloques
    group by dia_orden, dia, franja_orden, franja, semana
),

referencia as (
    select
        dia,
        franja,
        semana_buena(horas_ocupadas / horas_disponibles) as ocupacion_buena
    from por_semana
    where horas_disponibles > 0
    group by dia, franja
),

con_falta as (
    -- Lo cancelado cuenta para llegar a la semana buena: así no se suma dos veces.
    select
        s.*,
        r.ocupacion_buena,
        greatest(
            r.ocupacion_buena * s.horas_disponibles - s.horas_ocupadas - s.horas_canceladas, 0
        ) as horas_faltantes
    from por_semana as s
    inner join referencia as r on s.dia = r.dia and s.franja = r.franja
)

select
    *,
    horas_canceladas as horas_min,
    valor_canceladas as valor_min,
    horas_canceladas + horas_faltantes as horas_max,
    valor_canceladas + horas_faltantes * coalesce(tarifa_sin_reserva, 0) as valor_max
from con_falta;
