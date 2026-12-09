-- Each scenario has equal weight within its day type and weather category.
select
    (extract(isodow from f.scenario_date) < 6 and not f.holiday) as working_day,
    f.weather,
    h.position - 1 as hour,
    count(*) as scenario_count,
    round(avg(h.rentals), 1) as avg_rentals,
    max(f.created_at) as latest_forecast_at
from {{ source('app', 'forecasts') }} f
cross join lateral unnest(f.hourly) with ordinality as h(rentals, position)
group by 1, 2, 3
