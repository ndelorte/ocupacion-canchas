-- ¿Cuánta plata representan las horas vacías? El techo es todo lo vacío a precio de lista:
-- no es plata perdida. El rango realista es de valor_min a valor_max.
select
    dia,
    franja,
    sum(horas_disponibles) as horas_disponibles,
    round(100 * sum(horas_ocupadas) / sum(horas_disponibles), 1) as ocupacion,
    round(100 * any_value(ocupacion_buena), 1) as ocupacion_semana_buena,
    sum(horas_vacias) as horas_vacias,
    round(sum(valor_vacias))::bigint as valor_techo,
    round(sum(horas_min), 1) as horas_min,
    round(sum(valor_min))::bigint as valor_min,
    round(sum(horas_max), 1) as horas_max,
    round(sum(valor_max))::bigint as valor_max
from recuperable_semanal
group by dia_orden, dia, franja_orden, franja
order by dia_orden, franja_orden;
