-- ¿Qué días y horas quedan vacíos? Ocupación = horas ocupadas / horas disponibles.
select
    dia_semana,
    minuto // 60 as hora,
    count(*) filter (where disponible) / 2 as horas_disponibles,
    count(*) filter (where estado = 'ocupado') / 2 as horas_ocupadas,
    round(100 * horas_ocupadas / nullif(horas_disponibles, 0), 1) as ocupacion
from bloques
group by dia_semana, hora
order by dia_semana, hora;
