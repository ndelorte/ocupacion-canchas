-- ¿Cuánto se pierde cuando alguien cancela y nadie toma esa hora? Según el aviso con que canceló.
-- No cuenta la lluvia ni las horas que después se usaron para un torneo o mantenimiento.
with por_aviso as (
    select
        case
            when horas_aviso < 24 then '1. Menos de 24 h'
            when horas_aviso < 72 then '2. De 24 a 72 h'
            when horas_aviso >= 72 then '3. 72 h o más'
            else '4. Sin fecha de cancelación'
        end as aviso,
        count(*) / 2 as horas_canceladas,
        count(*) filter (where estado = 'ocupado') / 2 as horas_revendidas,
        count(*) filter (where vacio) / 2 as horas_perdidas,
        coalesce(sum(tarifa_hora / 2) filter (where vacio), 0) as valor_perdido,
        horas_revendidas / horas_canceladas as reventa
    from bloques
    where fue_cancelado and disponible
    group by aviso
),

con_siguiente as (
    select
        *,
        -- La reventa del tramo con más aviso; el último y los que no tienen fecha no tienen siguiente.
        lead(reventa) over (partition by aviso like '4.%' order by aviso asc) as reventa_siguiente
    from por_aviso
)

select
    aviso,
    horas_canceladas,
    horas_revendidas,
    horas_perdidas,
    round(100 * reventa, 1) as porcentaje_revendido,
    round(valor_perdido)::bigint as valor_perdido,
    -- ¿Y si avisaran antes y se revendiera como en el tramo siguiente? Con pocos casos puede dar
    -- negativo: ahí los datos no muestran que avisar antes ayude.
    round((reventa_siguiente - reventa) * horas_canceladas, 1) as horas_si_avisan_antes,
    round(
        (reventa_siguiente - reventa) * horas_canceladas * valor_perdido / nullif(horas_perdidas, 0)
    )::bigint as valor_si_avisan_antes
from con_siguiente
order by aviso;
