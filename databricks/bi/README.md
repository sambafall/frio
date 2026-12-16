# Power BI Desktop

Utiliser le [connecteur Databricks](https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop) avec une identité analyste et un SQL Warehouse accessible. Créer trois paramètres texte Host, HttpPath et Catalog, puis une requête vide nommée FrioGold et y coller [la fonction Power Query](FrioGold.pq). Ne jamais intégrer de jeton dans le code M.

Créer une requête par relation dans l’éditeur avancé, par exemple

```powerquery
let
    Source = FrioGold(Host, HttpPath, Catalog, "mart_thermosensibilite")
in
    Source
```

Utiliser le nom de la relation pour chaque requête. Choisir le mode Import pour ce volume. Après un job réussi, actualiser les données. Le bundle ne publie aucun rapport ni identifiant Power BI.

- Relier dim_region à chaque fait et mart par code_insee_region, en 1 vers plusieurs, filtre à sens unique.
- Relier dim_date au fait et aux deux vues quotidiennes par date_locale. Utiliser l’année du mart pour la thermosensibilité, qui n’a pas de clé journalière.
- Relier dim_heure au fait et à mart_thermosensibilite par heure_locale. L’heure de Paris se répète en automne, ts_hour reste en UTC.

## Page Thermosensibilité

Filtrer sur une année, une heure locale et un type de jour. Utiliser libelle_region en axe et la mesure suivante en valeur. Afficher n_obs et r2 en info-bulle. La mesure exige un groupe unique et au moins 30 couples, comme dans la restitution locale.

```dax
MW par degré de baisse =
IF (
    COUNTROWS ( mart_thermosensibilite ) = 1
        && MIN ( mart_thermosensibilite[n_obs] ) >= 30,
    - SELECTEDVALUE ( mart_thermosensibilite[gradient_mw_par_degre] )
)
```

## Page Charge résiduelle

Appeler `FrioGold(host, httpPath, catalog, "mart_grid_stress_index")`. Relier la table à `dim_region` par le code INSEE et filtrer une région. Tracer `residuelle_mw` et `ech_physiques_mw` par `ts_hour` avec l’indice en infobulle. Compter les heures au-dessus du 95e percentile avec la mesure suivante.

```dax
Heures de forte charge =
CALCULATE (
    COUNTROWS ( mart_grid_stress_index ),
    KEEPFILTERS ( mart_grid_stress_index[indice] >= 95 )
)
```

## Page Couverture et comparaison SDES

Importer `mart_reconciliation_sdes` et `mart_mix_energetique` avec la même fonction. Relier chacune à `dim_region`. Utiliser une matrice région × année pour afficher les écarts et les heures manquantes. La mesure suivante masque les totaux qui mélangeraient plusieurs périmètres.

```dax
Écart observé =
IF (
    COUNTROWS ( mart_reconciliation_sdes ) = 1,
    DIVIDE ( SELECTEDVALUE ( mart_reconciliation_sdes[ecart_pct] ), 100 )
)
```

Formater en pourcentage. Garder les cellules vides en cas de référence incomplète. Dans un visuel séparé, afficher les six filières annuelles en MWh avec leurs heures de couverture. Consulter la [méthode](../energie.md) avant toute comparaison.

## Page Électricité

Tracer par date la somme de consommation_observee_mwh de mart_consommation_regionale, puis eolien_observe_mwh et solaire_observe_mwh de mart_production_renouvelable. Afficher les heures couvertes à côté de chaque énergie. Les jours de changement d’heure comptent 23 ou 25 heures. Pour le détail horaire, afficher fct_consommation_horaire par région et ts_hour.
