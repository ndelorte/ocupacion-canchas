-- El año en un renglón. «Ingreso» es el alquiler de cancha: turnos del día, fijos y particulares.
with ingresos as (
    select sum(ingreso) as ingreso
    from bloques
)

select
    sum(r.horas_disponibles) as horas_disponibles,
    round(100 * sum(r.horas_ocupadas) / sum(r.horas_disponibles), 1) as ocupacion,
    round(i.ingreso)::bigint as ingreso,
    sum(r.horas_vacias) as horas_vacias,
    sum(r.horas_min) as horas_min,
    round(sum(r.horas_max), 1) as horas_max,
    round(sum(r.valor_vacias))::bigint as valor_techo,
    round(sum(r.valor_min))::bigint as valor_min,
    round(sum(r.valor_max))::bigint as valor_max,
    round(100 * sum(r.valor_min) / i.ingreso, 1) as min_sobre_ingreso,
    round(100 * sum(r.valor_max) / i.ingreso, 1) as max_sobre_ingreso
from recuperable_semanal as r
cross join ingresos as i
group by i.ingreso;
