-- ¿A dónde van todas las horas de cancha? Cada media hora está en un solo renglón.
select
    estado,
    disponible,
    count(*) / 2 as horas,
    round(100 * count(*) / sum(count(*)) over (), 1) as porcentaje_del_total,
    round(sum(ingreso))::bigint as ingreso,
    round(sum(case when vacio then tarifa_hora / 2 else 0 end))::bigint as valor_de_lista_vacio
from bloques
group by estado, disponible
order by disponible desc, horas desc;
