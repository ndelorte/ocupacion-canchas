-- ¿Cuánto se pierde cuando alguien cancela y nadie toma esa hora? Según el aviso con que canceló.
-- No cuenta la lluvia ni las horas que después se usaron para un torneo o mantenimiento.
select
    case
        when horas_aviso < 24 then '1. Menos de 24 h'
        when horas_aviso < 72 then '2. De 24 a 72 h'
        when horas_aviso >= 72 then '3. 72 h o más'
        else '4. Sin fecha de cancelación'
    end as aviso,
    count(*) / 2 as horas_canceladas,
    count(*) filter (where estado = 'ocupado') / 2 as horas_revendidas,
    round(100 * horas_revendidas / horas_canceladas, 1) as porcentaje_revendido,
    count(*) filter (where vacio) / 2 as horas_perdidas,
    round(coalesce(sum(tarifa_hora / 2) filter (where vacio), 0))::bigint as valor_perdido
from bloques
where fue_cancelado and disponible
group by aviso
order by aviso;
