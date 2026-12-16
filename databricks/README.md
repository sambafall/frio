# Frio sur Databricks

[![Architecture de Frio avec PySpark, dbt et Unity Catalog](architecture.svg)](architecture.svg)

Le [bundle](../databricks.yml) déploie trois [jobs Lakeflow](../resources/pipeline.yml). Un seul lancement de `frio` suffit. La planification mensuelle est en pause par défaut. Le millésime de démonstration est 2024, une année close disponible dans les extraits du projet.

| Étape | Traitement | Données publiées |
| --- | --- | --- |
| Python | Deux extractions parallèles, avec nouvelles tentatives sur les erreurs HTTP transitoires | CSV par source, exécution et année dans `frio_raw.landing` |
| PySpark | Deux chargements parallèles, contrôle des en-têtes et de la couverture, empreinte SHA-256 | Tables Delta `frio_bronze.eco2mix` et `frio_bronze.meteo` |
| dbt | Un `dbt build` sur SQL Warehouse, puis génération de la documentation | Deux modèles Silver, les référentiels des jours fériés et du SDES, dix modèles Gold |
| Power BI | [Fonction Power Query et mesures DAX](bi/README.md) | Lecture de Gold, actualisation à configurer dans Power BI |

Le pipeline local réutilise les extracteurs pour les tests, Streamlit et la réconciliation PostgreSQL. Il n’est pas appelé par les jobs.

## Du fichier source aux indicateurs

Les [extracteurs](../src/frio/ingestion/odre.py) lisent ODRÉ éco2mix définitif et Open-Meteo. Chaque nouveau lancement redemande les années sélectionnées aux API pour prendre en compte les corrections. Le [point d’entrée](../jobs/annual.py) dépose les CSV dans `/Volumes/<catalogue>/frio_raw/landing/<source>/<job.run_id>/<source>_<année>.csv`. Une nouvelle tentative de la même tâche peut remplacer son propre fichier.

[Bronze](../src/frio/ingestion/bronze.py) lit les champs utiles en chaînes, conserve leur provenance et remplace uniquement le millésime modifié via [replaceWhere](https://docs.databricks.com/aws/en/delta/selective-overwrite). Une empreinte identique à la version actuellement chargée produit `UNCHANGED`. À empreinte différente, une livraison doit contenir les douze régions configurées, des dates du millésime et au moins 99 % du nombre théorique de lignes par région. Le calcul tient compte des années bissextiles. Une année partielle est donc volontairement refusée. Ce seuil technique sur les lignes brutes ne mesure pas les créneaux distincts.

En cas de rejet, le chemin du fichier figure dans la vue `frio_monitoring.quarantine`. Le CSV reste dans le volume. Un rejet bloque dbt. La transaction Delta porte sur une table et une année à la fois. Si une autre année a déjà réussi, elle reste chargée. Relancer le job sur la plage concernée après correction.

Les [sources dbt](models/sources.yml) pointent vers Bronze. Silver traite les types, les doublons par région et instant UTC, les bornes, la continuité et les valeurs manquantes. Les tests de continuité supposent des années consécutives. Les modèles dbt sont reconstruits intégralement pour ce volume de données. Le warehouse doit utiliser le fuseau UTC.

| Relation Gold | Grain et usage |
| --- | --- |
| `dim_region`, `dim_date`, `dim_heure` | Dernier libellé de la région, calendrier français et heures de Paris |
| `fct_consommation_horaire` | Une ligne par région et heure UTC comportant deux demi-heures. La mesure de consommation peut être partielle, voir `mesures_conso`. La météo est facultative à ce stade. |
| `mart_thermosensibilite` | Pente signée en MW/°C, R² et effectif par région, année locale, type de jour et heure. Seuls les couples disponibles sous 15 °C sont retenus. |
| `mart_consommation_regionale` | Vue par région et jour local avec pointe de puissance et énergie des heures complètes |
| `mart_production_renouvelable` | Vue par région et jour local avec éolien, solaire et nombre d’heures couvertes par filière |
| `mart_mix_energetique` | Énergie annuelle par filière, pompage, échanges physiques et couverture horaire |
| `mart_grid_stress_index` | Rang historique de la charge résiduelle par région et heure UTC |
| `mart_reconciliation_sdes` | Comparaison annuelle avec les consommations régionales publiées par le SDES |

Les journées locales ont parfois 23 ou 25 heures. Une extraction par année UTC peut produire quelques observations de janvier de l’année locale suivante. Filtrer les groupes à faible effectif avant interprétation. L’exemple Power BI exige 30 observations. Le seuil de froid est réglable dans [dbt_project.yml](dbt_project.yml). Le calendrier couvre 2010 à 2030, ce qui borne les années UTC acceptées à 2010–2029.

## Préparer un environnement

1. Choisir `dev`, `test` ou `prod` et créer un catalogue dédié avec stockage géré. Prévoir un workspace Unity Catalog avec exécution serverless des tâches Python et dbt, un SQL Warehouse Pro ou serverless et un accès sortant vers ODRÉ, Open-Meteo et les dépendances Python.
2. Créer les cinq groupes de compte ci-dessous. Pour test ou production, remplacer **toutes** les occurrences de `frio_dev` dans [bootstrap.sql](governance/bootstrap.sql) par `frio_test` ou `frio_prod`, groupes compris. Exécuter le script avec un administrateur autorisé à créer et étiqueter les objets.
3. Affecter trois principaux de service distincts aux trois groupes techniques. Donner CAN USE sur le warehouse à dbt et aux analystes. Le principal de déploiement doit pouvoir créer les jobs et utiliser les identités d’exécution. Réserver `/Workspace/Frio/<cible>` au déploiement et accorder aux trois identités la lecture des fichiers synchronisés.
4. Si la variante dbt seule a déjà été déployée, inventorier les anciens objets et droits avant migration. Les nouveaux modèles ont changé de nom. Le script est additif et ne révoque aucun ancien accès. En particulier, retirer après revue les anciens droits d’écriture de dbt sur Bronze. Les anciennes tables ne sont pas supprimées automatiquement.

| Groupe de développement | Responsabilité et permissions prévues |
| --- | --- |
| `frio_dev_ingest` | Dépôt des fichiers et déclenchement des deux jobs enfants |
| `frio_dev_spark` | Lecture du volume, gestion de Bronze et journalisation des chargements |
| `frio_dev_dbt` | Lecture de Bronze, gestion de Silver et Gold, journalisation des tests |
| `frio_dev_analysts` | Lecture de toutes les relations présentes et futures de Gold |
| `frio_dev_ops` | Lecture des journaux, des rejets et des résultats des tests |

Les tags de schéma décrivent le domaine et l’usage. Contrôler les droits hérités et l’appartenance aux groupes dans Catalog Explorer. Le propriétaire effectif d’un objet créé par un job est à vérifier dans Unity Catalog. Le champ `meta.owner` de dbt est documentaire.

## Déployer puis lancer

Installer la CLI Databricks et configurer un profil d’authentification. Depuis la racine du dépôt, définir les variables d’environnement `BUNDLE_VAR_warehouse_id`, `BUNDLE_VAR_ingest_sp`, `BUNDLE_VAR_spark_sp`, `BUNDLE_VAR_dbt_sp` et `BUNDLE_VAR_alert_email`. Les valeurs des trois variables en `_sp` sont les identifiants d’application.

```sh
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run -t dev frio --params first_year=2019,last_year=2024
```

Pour une correction ciblée, donner la même année aux deux paramètres. La tâche [dbt de Lakeflow](https://docs.databricks.com/aws/en/jobs/dbt) utilise la connexion générée à partir du warehouse et de son identité. Le profil de travail local est exclu de la synchronisation.

Le [workflow de déploiement](../.github/workflows/deploy.yml) se déclenche manuellement après les tests. Configurer les environnements GitHub `dev`, `test` et `prod` avec [la fédération OIDC](https://docs.databricks.com/aws/en/dev-tools/auth/provider-github) et les variables DATABRICKS_HOST, DATABRICKS_CLIENT_ID, WAREHOUSE_ID, INGEST_SP, SPARK_SP, DBT_SP et ALERT_EMAIL. Protéger la cible de production. Le workflow déploie les définitions sans exécuter le pipeline. Pour automatiser les reprises, modifier d’abord les millésimes par défaut dans la ressource, puis définir la variable de bundle `schedule_status` à `UNPAUSED` sur la cible voulue. Le déclenchement est prévu le premier du mois à 6 h, heure de Paris.

## Vérifier et exploiter

- Lancer les tests locaux avec Python 3.11 et Java 17 via `make test`. Le test [SQL sur Spark](../tests/test_analytics.py) utilise un jeu synthétique autour du passage à l’heure d’été et une pente connue.
- Pour travailler sur dbt seul, créer un environnement Python séparé dans lequel installer `pip install -r databricks/requirements.txt`. Dans le dossier databricks, renseigner DATABRICKS_HOST sans protocole, DATABRICKS_HTTP_PATH, FRIO_CATALOG et DBT_ENV_SECRET_DATABRICKS_TOKEN. Lancer `dbt debug --profiles-dir .` puis `dbt build --profiles-dir .` après un chargement Bronze.
- Contrôler les [journaux et résultats](governance/checks.sql). Un échec d’extraction apparaît dans Lakeflow avant toute écriture Bronze. Une panne avant le hook dbt peut laisser le journal des tests incomplet. Les fichiers `manifest.json` et `run_results.json` complètent le suivi.
- Vérifier le lignage dans Catalog Explorer. Avec une identité analyste seule, la lecture de Gold doit réussir et celles de Bronze, Silver et du volume doivent échouer.
- Rejouer une année inchangée et vérifier les empreintes. En test, soumettre aussi un fichier incomplet pour vérifier le rejet et la conservation de la version précédente.
- Les tests dbt bloquent les descendants concernés. Les relations déjà matérialisées restent visibles. Actualiser Power BI uniquement après succès. Une publication atomique de l’ensemble du catalogue exigerait une étape de promotion supplémentaire.
- Définir avec l’équipe une durée de conservation des instantanés et journaux. Préserver les fichiers encore référencés en Bronze et les rejets en cours d’analyse. Aucune purge automatique n’est activée.
