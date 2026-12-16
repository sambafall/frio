# Comment lire les résultats de Frio

## Charge résiduelle

À chaque heure UTC, la table de faits moyenne les deux demi-heures par filière. Une valeur absente reste nulle au sens SQL. Le [mix annuel](models/gold/mart_mix_energetique.sql) somme les MW moyens pendant une heure et fournit les MWh observés et le nombre d’heures couvertes. Le pompage et les échanges conservent leur signe. La production nucléaire, thermique, hydraulique et les bioénergies complètent l’éolien et le solaire.

L’[indice](models/gold/mart_grid_stress_index.sql) classe la consommation diminuée de l’éolien et du solaire par région sur tout l’historique chargé. Il exige deux mesures pour chacune des trois séries. Les échanges physiques figurent à côté pour éviter un double comptage. Un indice de 95 indique une charge résiduelle élevée dans l’historique régional. La capacité du réseau et les contraintes de transit restent inconnues. Chaque nouveau millésime modifie le classement historique, ce qui justifie de recalculer la table en entier. Bronze limite les réécritures aux années modifiées et recharge une ancienne version du schéma éco2mix même à empreinte identique.

## Comparaison annuelle

Le [SDES](https://www.statistiques.developpement-durable.gouv.fr/donnees-locales-de-consommation-denergie) publie les consommations livrées par opérateur. Le [script](../scripts/sdes.py) agrège les lignes électriques régionales publiées en MWh. Le [fichier dbt](seeds/sdes_region.csv) fige les 72 couples région–année extraits le 16 décembre 2026. Pour l’actualiser, lancer `PYTHONPATH=src python scripts/sdes.py` depuis la racine, contrôler le diff et redéployer. Un chemin CSV facultatif permet de rejouer une extraction archivée.

Le [rapprochement](models/gold/mart_reconciliation_sdes.sql) calcule 100 × (ODRÉ observé / SDES publié − 1). Un écart positif indique un volume ODRÉ supérieur. L’année ODRÉ est en UTC. Les frontières calendaires, les pertes réseau et le périmètre des livraisons peuvent contribuer aux écarts. La comparaison seule ne permet pas de les attribuer.

- Enedis et RTE doivent tous deux figurer dans la région et aucune ligne de consommation ne doit être masquée. Ce filtre minimal ne garantit pas l’exhaustivité de tous les distributeurs.
- La tolérance est d’une heure ODRÉ manquante par an. Les contrôles comparent les heures valides aux 8 760 ou 8 784 heures attendues. Aucune valeur n’est imputée.
- Sur l’extraction utilisée, 2019 et 2020 n’ont aucune référence admissible. En 2021 et 2022, une seule région par an est comparable. En 2023 et 2024, les douze le sont. Ne pas agréger les pourcentages régionaux par addition.
- Les contrôles dbt vérifient la clé, la couverture et les conditions du calcul. Les 23 tests réussis ne garantissent pas une égalité des périmètres.

En 2024, la Provence-Alpes-Côte d’Azur présente 38,13 TWh observés contre 42,15 TWh publiés (−9,55 %). En Normandie, les volumes sont respectivement de 26,13 et 21,79 TWh (+19,95 %). Contrôler le détail par opérateur et les changements de périmètre avant d’interpréter ces écarts.

## Documentation et pilotage

Depuis le répertoire dbt, après configuration du profil, `dbt docs generate --static` écrit `target/static_index.html`. La variante hors ligne `dbt parse` puis `dbt docs generate --no-compile --empty-catalog --static` documente les modèles sans interroger le catalogue physique. Vérifier les [journaux](../free/checks.sql) et le résultat du job avant de rafraîchir les graphiques.
