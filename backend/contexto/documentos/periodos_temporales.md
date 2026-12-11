# Periodos temporales y análisis calendario

Las fechas de las ventas se almacenan en `dim_date` (`date`, `year`, `month`, `day`, `weekday`) unida mediante `date_sk`.

- Los periodos relativos se calculan sobre calendarios completos anclados a `CURRENT_DATE`:
  - Este año: `d.date >= date_trunc('year', CURRENT_DATE) AND d.date < date_trunc('year', CURRENT_DATE) + interval '1 year'`
  - Último año: `d.date >= date_trunc('year', CURRENT_DATE) - interval '1 year' AND d.date < date_trunc('year', CURRENT_DATE)`
  - Último mes: `d.date >= date_trunc('month', CURRENT_DATE) - interval '1 month' AND d.date < date_trunc('month', CURRENT_DATE)`
  - Último trimestre: `d.date >= date_trunc('quarter', CURRENT_DATE) - interval '3 months' AND d.date < date_trunc('quarter', CURRENT_DATE)`
- Para evolución mensual del año actual, agrupar por `date_trunc('month', d.date)::date` o `d.month` ordenando cronológicamente.
- Para el día de la semana con mayores ventas, agrupar por `d.weekday` y sumar `total_amount` con `is_return = false`.
- Si el usuario consulta por un mes específico sin indicar el año (por ejemplo, "mes de enero"), se debe pedir aclaración del año antes de consultar porque existen múltiples años en el Lakehouse.
