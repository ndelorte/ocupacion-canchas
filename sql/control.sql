-- Errores en los datos fijos del club que harían desaparecer horas sin avisar. Si hay alguno, no
-- se sigue. Los errores de los turnos no cortan: se descartan con su motivo (2_limpieza.sql).
select 'horarios.csv: hora ilegible o cierre antes de la apertura, día ' || dia_semana as problema
from horarios
where coalesce(cierra_min <= abre_min, true)

union all

select 'cierres.csv: hora ilegible o final antes del comienzo, fecha ' || fecha as problema
from cierres
where coalesce(hasta_min <= desde_min, true)

union all

select 'luz.csv: falta el mes o su hora, mes ' || meses.mes as problema
from (select unnest(range(1, 13)) as mes) as meses
left join luz as l on meses.mes = l.mes
where l.luz_min is null

union all

select 'tarifas.csv: falta sin_luz, con_luz o clase_particular' as problema
from tarifas
where sin_luz is null or con_luz is null or clase_particular is null

union all

select 'horarios.csv: renglón repetido, día ' || dia_semana as problema
from horarios
group by dia_semana
having count(*) > 1

union all

select 'luz.csv: renglón repetido, mes ' || mes as problema
from luz
group by mes
having count(*) > 1

union all

select 'canchas.csv: renglón repetido, cancha ' || cancha as problema
from canchas
group by cancha
having count(*) > 1;
