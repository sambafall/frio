# Frio | Thermosensibilité électrique des régions françaises

Frio estime comment la demande d’électricité varie avec la température dans les **12 régions de France métropolitaine continentale**. Le projet croise les données de consommation et de production d’ODRÉ avec les températures horaires d’Open-Meteo, puis compare les volumes annuels aux données du Service des données et études statistiques (SDES).

Le pipeline déployé sur **Databricks Free Edition** utilise **PySpark** pour charger les données dans Delta Lake et **dbt** pour construire et tester les modèles analytiques.

| Période étudiée | Observations horaires régionales | Tests dbt réussis | Fichiers rejoués sans réécriture |
| --- | --- | --- | --- |
| 2019 à 2024 | 631 224 | 23 sur 23 | 12 sur 12 |

En Auvergne-Rhône-Alpes, les jours ouvrés de 2024 à 18 h, la demande moyenne augmente de **211 MW par degré de baisse** sous 15 °C. Cette estimation locale repose sur 118 observations (R² = 0,78). Elle décrit une association statistique sans isoler l’effet du chauffage.

[Notebook SQL](free/Explorer.sql) · [Dashboard Databricks AI/BI](free/Frio.lvdash.json) · [Méthode et limites](databricks/energie.md) · [Déploiement](databricks/README.md)

## Indicateurs disponibles

| Indicateur | Granularité | Interprétation |
| --- | --- | --- |
| [Thermosensibilité](databricks/models/gold/mart_thermosensibilite.sql) | Région, année, type de jour et heure locale | Variation de puissance en MW/°C, coefficient de détermination et nombre d’observations |
| [Consommation](databricks/models/gold/mart_consommation_regionale.sql) | Région et jour local | Énergie observée en MWh et pointe horaire en MW |
| [Éolien et solaire](databricks/models/gold/mart_production_renouvelable.sql) | Région et jour local | Énergie produite et heures couvertes par filière |
| [Mix électrique](databricks/models/gold/mart_mix_energetique.sql) | Région et année UTC | Production de six filières, pompage et échanges physiques |
| [Grid Stress Index](databricks/models/gold/mart_grid_stress_index.sql) | Région et heure UTC | Rang de la charge résiduelle dans l’historique régional, sur une échelle de 0 à 100 |
| [Rapprochement SDES](databricks/models/gold/mart_reconciliation_sdes.sql) | Région et année UTC | Écart relatif entre consommation observée et livraisons publiées, avec contrôle de couverture |

## Architecture

[![Architecture Databricks de Frio](databricks/architecture.svg)](databricks/architecture.svg)

**Lakeflow Jobs** orchestre les traitements. **Unity Catalog** organise les fichiers, les tables Delta et les journaux dans des schémas distincts. Le schéma illustre le déploiement multi-identités et trois exemples de restitution Power BI.

| Étape | Traitement |
| --- | --- |
| Extraction avec Python | Les API éco2mix et Open-Meteo fournissent les données annuelles. Sur Free Edition, Python génère les CSV localement avant leur transfert dans un volume Unity Catalog. Un [script dédié](scripts/sdes.py) agrège le référentiel SDES versionné dans le dépôt. |
| Bronze avec PySpark | PySpark contrôle les en-têtes et la couverture régionale, calcule une empreinte SHA-256 et conserve la provenance des fichiers. Si le fichier et son schéma sont inchangés, le chargement est ignoré. En cas de correction, `replaceWhere` remplace uniquement l’année concernée. |
| Silver et Gold avec dbt | Le SQL Warehouse exécute le typage, le dédoublonnage, l’agrégation horaire et la jointure avec la météo. dbt reconstruit les modèles à chaque exécution pour recalculer les percentiles sur tout l’historique. |
| Restitution | Le notebook SQL et le tableau de bord Databricks AI/BI interrogent les tables Gold. Le [connecteur Power Query et les mesures DAX](databricks/bi/README.md) permettent de les exploiter dans Power BI. |

## Qualité et gouvernance

Les mesures éco2mix contiennent des doublons au printemps et une heure manquante par région lors du passage à l’heure d’hiver. Les calculs utilisent des instants UTC distincts. Le calendrier métier suit le fuseau `Europe/Paris`. Les heures absentes restent visibles dans les indicateurs de couverture.

Les [journaux d’exploitation](free/checks.sql) permettent de suivre les chargements, les rejets et les résultats des tests. Le [contrat dbt de l’indice](databricks/models/energie.yml) fixe les noms et types de ses colonnes. Les [droits Unity Catalog](databricks/governance/bootstrap.sql) du déploiement multi-identités séparent les rôles d’ingestion, de transformation, d’analyse et d’exploitation. Leur validation avec des identités distinctes reste à réaliser.

## Méthode et limites

### Sensibilité au froid

Une régression linéaire estime la variation de la demande par degré sous 15 °C. Le calcul distingue les régions, les années, les heures locales et les types de jour. La température du chef-lieu représente toute la région, ce qui limite la précision géographique.

### Charge résiduelle

Frio soustrait la production éolienne et solaire de la consommation horaire, puis classe le résultat dans l’historique de chaque région. Les échanges physiques figurent à part. Un indice de 95 indique une charge résiduelle élevée pour la région. Il ne permet pas de conclure à une saturation du réseau.

### Comparaison avec le SDES

Le rapprochement annuel tolère une heure manquante par région, sans estimer la valeur absente. Il exige la présence d’Enedis et de RTE dans le référentiel régional et exclut les données masquées. Sur 72 combinaisons de région et d’année, **26 permettent une comparaison**, dont les 12 régions en 2023 et en 2024. Les [écarts de périmètre](databricks/energie.md) limitent l’interprétation des résultats.

## Déploiement et exécution

| Environnement | Usage | Documentation |
| --- | --- | --- |
| Databricks Free Edition | Chargement des fichiers, exécution de Lakeflow et exploration de Gold | [Guide Free Edition](free/README.md) |
| Databricks multi-identités | Déploiement des jobs, configuration des groupes et habilitations | [Guide Databricks](databricks/README.md) |
| Local | Calcul de la thermosensibilité avec Spark, tests et simulation Streamlit | [Makefile](Makefile) |

### Exécution locale

La variante locale utilise Python 3.11, Java, GNU Make et [uv](https://docs.astral.sh/uv/) dans un environnement de type Unix, notamment WSL. Elle réutilise les extracteurs et exécute les transformations Spark sans dépendre d’un workspace Databricks.

```bash
make install
make doctor
make all START=2019 END=2024
make app
```

[Streamlit](app/streamlit_app.py) affiche les gradients régionaux et le [rapport qualité](config/quality_rules.yaml). Le simulateur applique une baisse de température et une variation hypothétique de la sensibilité au froid aux créneaux disposant d’au moins 30 observations.

### Tests et comparaison avec PostgreSQL

```bash
make test
make lint
```

Après génération des données locales, la comparaison facultative avec PostgreSQL mesure les écarts entre les calculs Spark et PL/pgSQL. Elle nécessite Docker Compose.

```bash
docker compose up -d
PYTHONPATH=src .venv/bin/python scripts/load_postgres.py
PYTHONPATH=src .venv/bin/python scripts/reconcile.py
```

Le stockage local peut également utiliser MinIO avec `FRIO_STORAGE=s3` après création du compartiment `frio` et chargement des données dans cet environnement.
