# Frio sur Databricks Free Edition

Le [bundle personnel](databricks.yml) exécute deux tâches PySpark en parallèle puis `dbt build` sur le SQL Warehouse. Il est lancé à la demande avec le profil OAuth `frio-free`. Les fichiers déployés sont une copie du dépôt local au moment du déploiement. Un commit Git ne déclenche aucun envoi.

[Free Edition limite les domaines Internet autorisés et le calcul](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). L’extraction reste locale. Le job ne sollicite pas directement ODRÉ ou Open-Meteo. Les données, leurs métadonnées et les résultats des contrôles sont dans le catalogue géré `workspace`. Aucun droit supplémentaire n’est accordé. La séparation des identités et les environnements dev, test et prod relèvent du [bundle principal](../databricks/README.md).

## Relancer sur le poste configuré

Depuis la racine du dépôt sous PowerShell, avec la CLI Databricks installée pour le projet, utiliser les commandes suivantes. Le nom du profil et la cible sont explicites pour éviter de déployer le bundle principal par erreur.

```powershell
$cli = (Resolve-Path .venv-tools/cli/databricks.exe).Path
Set-Location free
& $cli bundle summary -t free --profile frio-free
& $cli bundle run -t free --profile frio-free frio
```

Après modification du code, valider et redéployer avant la prochaine exécution.

```powershell
& $cli bundle validate --strict -t free --profile frio-free
& $cli bundle deploy -t free --profile frio-free --fail-on-active-runs
```

Le job lit 2019 à 2024 par défaut. Le lot `2024` désigne le dossier commun aux six années. Un fichier dont l’empreinte et la version du schéma sont identiques au dernier chargement est ignoré en Bronze. dbt reconstruit les modèles Silver et Gold à chaque exécution. Le script [checks.sql](checks.sql) se lance dans l’éditeur SQL pour vérifier les journaux, les tests, les heures régionales et le classement à 18 h les jours ouvrés.

## Reproduire sur un autre poste

1. Installer la CLI Databricks. Remplacer la première commande ci-dessus par `$cli = (Get-Command databricks).Source` pour une installation système. Lancer `& $cli auth login --profile frio-free` puis sélectionner le workspace Free Edition dans le navigateur.
2. Depuis `free/`, afficher les entrepôts avec `& $cli warehouses list --profile frio-free`. Définir `$env:BUNDLE_VAR_warehouse_id` avec l’identifiant du warehouse serverless. Sur ce poste, la valeur est déjà enregistrée dans `.databricks/bundle/free/variable-overrides.json`, exclu de Git. Aucun jeton n’est à saisir dans le dépôt.
3. Vérifier que les schémas `workspace.frio*` sont disponibles pour ce projet. Exécuter [setup.sql](setup.sql) dans l’éditeur SQL du workspace pour initialiser le volume, les schémas et les journaux. Ne pas exécuter le script des groupes de la version multi-identités.
4. Si les CSV sont absents, lancer `make ingest START=2019 END=2024` à la racine dans l’environnement local décrit dans le [README](../README.md). Charger les douze fichiers depuis `free/`, puis valider, déployer et lancer le job.

```powershell
$batch = "2024"
foreach ($year in 2019..2024) {
  foreach ($source in @("eco2mix", "meteo")) {
    $file = "${source}_${year}.csv"
    $dest = "dbfs:/Volumes/workspace/frio_raw/landing/$source/$batch"
    & $cli fs mkdir $dest --profile frio-free
    if ($LASTEXITCODE) { throw "Échec de création du dossier $dest" }
    & $cli fs cp "../data/raw/$source/$file" "$dest/$file" --profile frio-free
    if ($LASTEXITCODE) { throw "Échec de copie de $file" }
  }
}
```

Pour une correction, conserver les anciens fichiers, choisir un nouvel identifiant numérique de lot, déposer les deux sources et préciser les paramètres du job. Les années doivent être closes et consécutives pour les contrôles de continuité.

```powershell
& $cli bundle run -t free --profile frio-free --params "first_year=2024,last_year=2024,batch_id=$batch" frio
```

## Démonstration

Les fichiers [Explorer.sql](Explorer.sql) et [Frio.lvdash.json](Frio.lvdash.json) sont indépendants du déploiement du job.
Importer le premier comme notebook SQL et le second comme dashboard AI/BI dans son dossier personnel.
Choisir le warehouse du job. Les deux utilisent `workspace.frio_gold`.
Le dashboard reste en brouillon. Une modification locale de ces deux fichiers exige un nouvel import.
