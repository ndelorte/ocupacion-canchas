-- La tabla central: un renglón por cancha y media hora con el club abierto.

create or replace table grilla as
with dias as (
    select unnest(generate_series(desde, hasta, interval 1 day))::date as fecha
    from periodo
),

minutos as (
    select unnest(range(0, 1440, 30)) as minuto
)

select
    dias.fecha,
    c.cancha,
    minutos.minuto,
    h.dia_semana,
    date_trunc('week', dias.fecha)::date as semana,
    case h.dia_semana when 6 then 2 when 7 then 3 else 1 end as dia_orden,
    case h.dia_semana when 6 then 'Sábado' when 7 then 'Domingo' else 'Lunes a viernes' end as dia,
    f.franja_orden,
    f.franja,
    case when minutos.minuto >= l.luz_min then t.con_luz else t.sin_luz end as tarifa_hora
from dias
inner join horarios as h on isodow(dias.fecha) = h.dia_semana
inner join minutos on h.abre_min <= minutos.minuto and h.cierra_min > minutos.minuto
inner join franjas as f on minutos.minuto >= f.desde_min and minutos.minuto < f.hasta_min
inner join luz as l on month(dias.fecha) = l.mes
cross join canchas as c
cross join tarifas as t;

-- Cada turno, partido en medias horas y con su precio repartido según la tarifa de cada una:
-- en un turno de 17:30 a 18:30, la media hora con luz se lleva una parte mayor.
create or replace table turno_bloques as
with partidos as (
    select
        tu.id,
        tu.tipo,
        tu.estado,
        tu.precio_cargado,
        tu.cancelado_el,
        tu.motivo_cancelacion,
        tu.desde_min,
        g.fecha,
        g.cancha,
        g.minuto,
        case
            when tu.tipo in ('dia', 'fijo') then g.tarifa_hora / 2
            when tu.tipo = 'clase_particular' then ta.clase_particular / 2
            else 0 -- clases grupales y torneos no pagan por hora de cancha
        end as lista_bloque
    from turnos_revisados as tu
    inner join grilla as g
        on
            tu.fecha = g.fecha
            and tu.cancha = g.cancha
            and tu.desde_min <= g.minuto
            and tu.hasta_min > g.minuto
    cross join tarifas as ta
    where tu.motivo_descarte is null
),

con_lista as (
    select
        *,
        sum(lista_bloque) over (partition by id) as lista_turno
    from partidos
)

select
    *,
    case
        when lista_turno = 0 then 0
        when precio_cargado is null or precio_es_error(precio_cargado, lista_turno) then lista_bloque
        else precio_cargado * lista_bloque / lista_turno
    end as ingreso
from con_lista;

-- Cada bloque termina en un solo estado, en este orden de prioridad.
create or replace table bloques as
with confirmados as (
    -- Si dos turnos confirmados se pisan, la cancha se cuenta una vez: queda el torneo y, si no
    -- hay torneo, el de id menor.
    select
        fecha,
        cancha,
        minuto,
        arg_min(tipo, (tipo != 'torneo', id)) as tipo,
        arg_min(ingreso, (tipo != 'torneo', id)) as ingreso
    from turno_bloques
    where estado = 'confirmado'
    group by fecha, cancha, minuto
),

cancelados as (
    -- La última cancelación del bloque; las de lluvia no son una decisión del cliente.
    select
        fecha,
        cancha,
        minuto,
        arg_max(
            date_diff('minute', cancelado_el, fecha + to_minutes(desde_min)) / 60, cancelado_el
        ) as horas_aviso
    from turno_bloques
    where estado in ('cancelado', 'liberado') and motivo_cancelacion is distinct from 'lluvia'
    group by fecha, cancha, minuto
),

cerrados as (
    select
        g.fecha,
        g.cancha,
        g.minuto,
        bool_or(ci.motivo = 'lluvia') as lluvia
    from grilla as g
    inner join cierres as ci
        on
            g.fecha = ci.fecha
            and (ci.cancha is null or g.cancha = ci.cancha)
            and g.minuto >= ci.desde_min
            and g.minuto < ci.hasta_min
    group by g.fecha, g.cancha, g.minuto
)

select
    g.*,
    case
        when ce.lluvia then 'lluvia'
        when ce.fecha is not null then 'mantenimiento'
        when co.tipo = 'torneo' then 'torneo'
        when co.fecha is not null then 'ocupado'
        when ca.fecha is not null then 'cancelado sin reventa'
        else 'sin reserva'
    end as estado,
    estado in ('ocupado', 'cancelado sin reventa', 'sin reserva') as disponible,
    estado in ('cancelado sin reventa', 'sin reserva') as vacio,
    case when estado = 'ocupado' then co.tipo end as tipo,
    case when estado = 'ocupado' then co.ingreso else 0 end as ingreso,
    ca.fecha is not null as fue_cancelado,
    ca.horas_aviso
from grilla as g
left join confirmados as co on g.fecha = co.fecha and g.cancha = co.cancha and g.minuto = co.minuto
left join cancelados as ca on g.fecha = ca.fecha and g.cancha = ca.cancha and g.minuto = ca.minuto
left join cerrados as ce on g.fecha = ce.fecha and g.cancha = ce.cancha and g.minuto = ce.minuto;
