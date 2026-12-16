# Frio — Thermosensibilité électrique des régions françaises

Frio estime la variation de la demande électrique associée à une baisse de température dans les **12 régions de France métropolitaine continentale**. Le projet croise les mesures de consommation et de production d’ODRÉ avec les températures horaires d’Open-Meteo. Les données du SDES fournissent une référence annuelle indépendante.

En Auvergne-Rhône-Alpes, les jours ouvrés de 2024 à 18 h, **une baisse de 1 °C sous le seuil de 15 °C est associée à une hausse moyenne de 211 MW**. Cette estimation issue du calcul local repose sur 118 observations (R² = 0,78). Elle décrit la relation observée pour ce créneau, sans isoler l’effet causal du chauffage.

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

1. **Extraction Python** — les API éco2mix et Open-Meteo alimentent un volume de fichiers CSV annuels. Sur Free Edition, l’extraction s’effectue localement avant le transfert dans le volume. Le référentiel SDES est préparé séparément par [un script d’agrégation](scripts/sdes.py) et versionné dans le dépôt.
2. **Bronze avec PySpark** — les traitements contrôlent les en-têtes et la couverture régionale, calculent une empreinte SHA-256 et enregistrent la provenance. À fichier et schéma inchangés, le chargement est ignoré. Une correction remplace uniquement l’année concernée avec `replaceWhere`.
3. **Silver et Gold avec dbt** — le SQL Warehouse exécute le typage, le dédoublonnage, l’agrégation horaire, la jointure météo et les calculs métier. Les modèles sont reconstruits à chaque exécution, notamment pour recalculer les percentiles sur tout l’historique.
4. **Restitution** — le notebook SQL et le dashboard AI/BI interrogent les tables Gold. Le [connecteur Power Query et les mesures DAX](databricks/bi/README.md) permettent leur exploitation dans Power BI.

## Couverture et qualité des données

Le traitement **2019–2024** exécuté sur Databricks Free Edition a produit **631 224 observations horaires régionales** avec une température et un indice de charge résiduelle. Les 23 tests dbt ont réussi. Lors du rejeu, les 12 fichiers annuels ont été reconnus comme inchangés, sans réécriture en Bronze.

Les mesures éco2mix contiennent des doublons au printemps et une heure manquante par région lors du passage à l’heure d’hiver. Les calculs utilisent des instants UTC distincts. Le calendrier métier suit le fuseau `Europe/Paris`. Les heures absentes restent visibles dans les indicateurs de couverture.

Les [journaux d’exploitation](free/checks.sql) permettent de suivre les chargements, les rejets et les résultats des tests. Le [contrat dbt de l’indice](databricks/models/energie.yml) fixe les noms et types de ses colonnes. Les [droits Unity Catalog](databricks/governance/bootstrap.sql) du déploiement multi-identités séparent les rôles d’ingestion, de transformation, d’analyse et d’exploitation. Leur validation avec des identités distinctes reste à réaliser.

## Méthode et limites

- **Température** — une régression linéaire estime la pente de la consommation en fonction de la température sous 15 °C. Une pente négative traduit une hausse de la demande lorsque la température baisse. Un seul point météo par région, situé au chef-lieu, limite la représentativité géographique.
- **Charge résiduelle** — la consommation horaire diminuée de la production éolienne et solaire est classée par région. Les échanges physiques sont présentés séparément. L’indice expérimental mesure la rareté historique d’un niveau de charge. Il ne permet pas de déduire un risque de saturation du réseau.
- **Comparaison annuelle** — le calcul accepte au maximum une heure manquante par an, sans imputation. Il exige la présence d’Enedis et de RTE dans le référentiel régional et exclut les données masquées. Sur les 72 couples région–année, 26 permettent une comparaison, dont les 12 régions en 2023 et en 2024. Les [écarts de périmètre](databricks/energie.md) limitent l’interprétation des résultats.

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
