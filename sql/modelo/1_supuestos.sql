-- Todo lo que se eligió a mano está acá. Cambiar un valor y volver a correr rehace el análisis.

create or replace table franjas as
select *
from (
    values
        (1, 'Mañana (8 a 12)', 480, 720),
        (2, 'Mediodía (12 a 15)', 720, 900),
        (3, 'Tarde (15 a 18)', 900, 1080),
        (4, 'Noche (18 al cierre)', 1080, 1440)
) as t (franja_orden, franja, desde_min, hasta_min);

-- «Semana buena» de una franja: la que supera a 3 de cada 4 semanas de esa misma franja.
create or replace macro semana_buena(ocupacion) as quantile_cont(ocupacion, 0.75);

-- Un precio de más de 3 veces la tarifa se toma como error de tipeo.
create or replace macro precio_es_error(precio, lista) as precio > 3 * lista;

create or replace table descuentos as
select * from (values (0.10), (0.20), (0.30)) as t (descuento);

-- De cada 100 horas nuevas con descuento, cuántas son de gente que ya jugaba en otro horario
-- y solo se mudó para pagar menos.
create or replace table mudanzas as
select * from (values (0.0), (0.3)) as t (mudados);
