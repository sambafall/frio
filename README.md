# frio — Quand le froid frappe, quelles régions plient ?

Pipeline Spark / Delta Lake qui mesure la **thermosensibilité électrique** des régions françaises
(MW de consommation en plus par °C en moins) à partir de données ouvertes, avec un **moteur de
contrôle qualité** et un **miroir PL/pgSQL** du calcul pour comparer les deux approches.

> Statut : squelette fonctionnel. Les transformations et le moteur qualité sont testés
> (`make test`). L'exécution de bout en bout (ingestion réelle, Delta, MinIO, PostgreSQL) est à
> valider sur ta machine : voir « Ce qui reste à vérifier ».

## Question

Où et à quel point la consommation d'électricité réagit-elle au froid, et comment cela évolue-t-il
(régions, années, heures, jours ouvrés / week-ends) ?

## Architecture

```
ODRÉ éco2mix régional (API)  ─┐                                   ┌─> Streamlit
Open-Meteo (T° horaire)      ─┴─> raw CSV ─> bronze ─> silver ─> gold ──┤
                                   (Delta, rechargement par année)   │
                                                  quality (YAML) ──> report.json
gold/hourly ──> PostgreSQL ──> frio.thermosensibilite() (PL/pgSQL) ──> réconciliation Spark ↔ PG
```

- **bronze** : brut + `_source_file`, `_ingested_at`; rechargement incrémental par année (`replaceWhere`).
- **silver** : types, dédoublonnage, timestamps UTC.
- **gold** : conso horaire (heures complètes uniquement) jointe à la température, calendrier en heure
  locale Europe/Paris (jours fériés via `holidays`), gradient par région × année × type de jour × heure.
- **qualité** : règles déclaratives dans `config/quality_rules.yaml` (schema drift, doublons, taux de
  nuls, valeurs aberrantes, continuité temporelle). Rapport JSON affiché dans l'app.

## Méthode (volontairement simple, et dite comme telle)

- Gradient = pente de la régression `conso ~ température` pour T < 15 °C (`FRIO_THRESHOLD_C`).
- Une station météo par région (chef-lieu) : biais connu. Piste : moyenne pondérée par la population.
- Régression calculée par heure locale pour neutraliser le cycle journalier.
- Les chiffres nationaux publiés par RTE (de l'ordre de 2 400 MW/°C) servent de test de cohérence
  et non de vérité : vérifie la valeur exacte et l'année dans leur publication avant de la citer.

## Lancer
`make install` crée un environnement Python 3.11 (`.venv`) avec [uv](https://docs.astral.sh/uv/) et installe les dépendances.
Aucune activation n'est nécessaire : les cibles `make` utilisent directement `.venv/bin/python`. 


```bash

make install                    
make doctor                      # versions de Python, Java, PySpark
make all START=2019 END=2024     # ingest -> bronze -> silver -> quality -> gold
make app                         # Streamlit
make test && make lint
```

Avec PostgreSQL et MinIO :

```bash
docker compose up -d
python scripts/load_postgres.py      # gold/hourly -> frio.hourly
python scripts/reconcile.py          # écart Spark vs PL/pgSQL + temps
FRIO_STORAGE=s3 make silver          # lac sur MinIO (créer d'abord le bucket "frio" sur :9001)
```

## Honnêteté sur le volume

éco2mix régional sur 6 ans représente quelques millions de lignes : ce n'est pas du big data, et
PostgreSQL peut battre Spark sur ce volume. Le projet démontre le **modèle d'architecture** et la
**migration de logique SQL vers Spark**, pas un gain de performance. Pour justifier Spark à plus
grande échelle : DPE de l'ADEME, météo par station.

## Ce qui reste à vérifier (avant de le présenter)

1. Colonnes de `eco2mix-regional-cons-def` sur ODRÉ (`date_heure`, `code_insee_region`,
   `consommation`, `eolien`, `solaire`) et paramètres `where` / `timezone` de l'export.
2. Chargement Delta + `replaceWhere` en conditions réelles (non exécuté ici : pas d'accès Maven).
3. Couverture temporelle : éco2mix définitif est publié avec un retard ; ajouter `eco2mix-regional-tr` pour le récent.
4. Valeurs de `reconcile.py` (écart attendu ~ 1e-9) et ordre de grandeur national.

## Roadmap

- [ ] Grid Stress Index (charge résiduelle = conso − éolien − solaire, + imports)
- [ ] Réconciliation avec SDES (expliquer l'écart de périmètre, ne pas le forcer)
- [ ] Notebook Databricks Free Edition (même code)
- [ ] Orchestration (Airflow / Databricks Workflows), monitoring
- [ ] Simulateur Streamlit (−X °C, +Y % chauffage électrique)

## À savoir expliquer en entretien

Partitions et shuffle · `regr_slope` en agrégation distribuée · pourquoi `replaceWhere` · ACID Delta ·
heures d'été/hiver (les calculs sont en UTC, le calendrier en heure locale) · limites d'une
station par région · pourquoi PL/pgSQL gagne ici et quand ce ne serait plus le cas.
