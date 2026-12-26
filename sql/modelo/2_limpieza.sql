-- De los CSV (todo texto) a turnos con tipos correctos. Lo que no se puede usar no se borra:
-- queda en turnos_revisados con el motivo del descarte.

-- Acepta 18:30 y 18:30:00.
create or replace macro a_hora(texto) as
coalesce(try_strptime(trim(texto), '%H:%M'), try_strptime(trim(texto), '%H:%M:%S'));

create or replace macro a_minutos(texto) as hour(a_hora(texto)) * 60 + minute(a_hora(texto));

create or replace table canchas as
select numero::integer as cancha from canchas_csv;

create or replace table periodo as
select
    desde::date as desde,
    hasta::date as hasta
from periodo_csv;

create or replace table horarios as
select
    dia_semana::integer as dia_semana,
    a_minutos(abre) as abre_min,
    a_minutos(cierra) as cierra_min
from horarios_csv;

create or replace table luz as
select
    mes::integer as mes,
    a_minutos(desde) as luz_min
from luz_csv;

create or replace table tarifas as
select
    max(precio_hora::integer) filter (where concepto = 'sin_luz') as sin_luz,
    max(precio_hora::integer) filter (where concepto = 'con_luz') as con_luz,
    max(precio_hora::integer) filter (where concepto = 'clase_particular') as clase_particular
from tarifas_csv;

create or replace table cierres as
select
    fecha::date as fecha,
    cancha::integer as cancha, -- vacía = todas las canchas
    a_minutos(desde) as desde_min,
    a_minutos(hasta) as hasta_min,
    lower(trim(motivo)) as motivo
from cierres_csv;

create or replace table turnos_revisados as
with normalizados as (
    select
        trim(id) as id,
        coalesce(
            try_strptime(trim(fecha), '%Y-%m-%d'),
            try_strptime(trim(fecha), '%d/%m/%Y')
        )::date as fecha,
        try_cast(regexp_extract(cancha, '\d+') as integer) as cancha,
        a_minutos(desde) as desde_min,
        a_minutos(hasta) as hasta_min,
        -- « Clase Particular» y «día» pasan a clase_particular y dia
        replace(strip_accents(lower(trim(tipo))), ' ', '_') as tipo,
        lower(trim(estado)) as estado,
        -- Pesos enteros: «$ 14.000» pasa a 14000
        try_cast(regexp_replace(precio, '[^0-9]', '', 'g') as integer) as precio_cargado,
        coalesce(
            try_strptime(trim(cancelado_el), '%Y-%m-%d %H:%M'),
            try_strptime(trim(cancelado_el), '%Y-%m-%d %H:%M:%S')
        ) as cancelado_el,
        lower(trim(motivo_cancelacion)) as motivo_cancelacion
    from turnos_csv
),

numerados as (
    select
        *,
        -- Si un id se repite, queda la cancelación más nueva; si no hay fecha, cualquier renglón
        -- que no esté confirmado.
        row_number() over (
            partition by id
            order by cancelado_el desc nulls last, coalesce(estado, '') = 'confirmado' asc
        ) as repeticion
    from normalizados
)

select
    n.*,
    case
        when n.id is null then 'sin id'
        when n.repeticion > 1 then 'renglón repetido'
        when n.fecha is null then 'fecha ilegible'
        when n.fecha not between p.desde and p.hasta then 'fuera del período'
        when c.cancha is null then 'cancha inexistente'
        when n.desde_min is null or n.hasta_min is null then 'hora ilegible'
        when n.hasta_min <= n.desde_min or n.desde_min % 30 != 0 or n.hasta_min % 30 != 0
            then 'horario inválido'
        when h.dia_semana is null or n.desde_min < h.abre_min or n.hasta_min > h.cierra_min
            then 'fuera del horario del club'
        when coalesce(n.tipo, '') not in ('dia', 'fijo', 'clase_particular', 'clase_grupal', 'torneo')
            then 'tipo desconocido'
        when coalesce(n.estado, '') not in ('confirmado', 'cancelado', 'liberado')
            then 'estado desconocido'
    end as motivo_descarte
from numerados as n
cross join periodo as p
left join canchas as c on n.cancha = c.cancha
left join horarios as h on isodow(n.fecha) = h.dia_semana;
