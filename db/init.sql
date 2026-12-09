CREATE TABLE forecasts (
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    scenario_date date NOT NULL,
    holiday boolean NOT NULL,
    temp_c real NOT NULL CHECK (temp_c BETWEEN -8 AND 39),
    weather smallint NOT NULL CHECK (weather BETWEEN 1 AND 4),
    hourly integer[] NOT NULL CHECK (cardinality(hourly) = 24 AND array_position(hourly, NULL) IS NULL AND 0 <= ALL(hourly)),
    model_version text NOT NULL
);
CREATE INDEX forecasts_latest ON forecasts (created_at DESC, id);

CREATE ROLE dashboard LOGIN PASSWORD 'dashboard_demo';
GRANT USAGE ON SCHEMA public TO dashboard;
GRANT SELECT ON forecasts TO dashboard;
CREATE SCHEMA analytics;
GRANT USAGE ON SCHEMA analytics TO dashboard;
ALTER DEFAULT PRIVILEGES IN SCHEMA analytics GRANT SELECT ON TABLES TO dashboard;
