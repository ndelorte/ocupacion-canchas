-- ¿Qué se corrigió o descartó al limpiar?
select
    'descartado: ' || motivo_descarte as problema,
    count(*) as cantidad
from turnos_revisados
where motivo_descarte is not null
group by motivo_descarte

union all

select
    'corregido: precio vacío o con error de tipeo' as problema,
    count(distinct id) as cantidad
from turno_bloques
where lista_turno > 0 and (precio_cargado is null or precio_es_error(precio_cargado, lista_turno))

union all

select
    'contado una vez: medias horas con dos turnos confirmados' as problema,
    count(*) as cantidad
from (
    select fecha
    from turno_bloques
    where estado = 'confirmado'
    group by fecha, cancha, minuto
    having count(*) > 1
)

union all

select
    'no contado: turnos confirmados en horas de lluvia' as problema,
    count(distinct tb.id) as cantidad
from turno_bloques as tb
inner join bloques as b on tb.fecha = b.fecha and tb.cancha = b.cancha and tb.minuto = b.minuto
where tb.estado = 'confirmado' and b.estado = 'lluvia'
order by problema;
