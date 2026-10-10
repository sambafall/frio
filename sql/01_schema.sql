-- Miroir PL/pgSQL du calcul Spark (frio.transform.thermosensitivity).
CREATE SCHEMA IF NOT EXISTS frio;

CREATE TABLE IF NOT EXISTS frio.hourly (
    code_insee_region text             NOT NULL,
    ts_hour           timestamptz      NOT NULL,
    conso_mw          double precision NOT NULL,
    temperature       double precision NOT NULL,
    date_locale       date,
    heure_locale      integer,
    annee             integer,
    type_jour         text,
    PRIMARY KEY (code_insee_region, ts_hour)
);

CREATE OR REPLACE FUNCTION frio.thermosensibilite(p_seuil double precision DEFAULT 15)
RETURNS TABLE (
    code_insee_region     text,
    annee                 integer,
    type_jour             text,
    heure_locale          integer,
    gradient_mw_par_degre double precision,
    r2                    double precision,
    n_obs                 bigint
)
LANGUAGE plpgsql STABLE AS $$
BEGIN
    RETURN QUERY
    SELECT h.code_insee_region, h.annee, h.type_jour, h.heure_locale,
           regr_slope(h.conso_mw, h.temperature),
           regr_r2(h.conso_mw, h.temperature),
           count(*)::bigint
    FROM frio.hourly h
    WHERE h.temperature < p_seuil
    GROUP BY h.code_insee_region, h.annee, h.type_jour, h.heure_locale;
END;
$$;
