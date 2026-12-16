// Requête vide Power Query nommée FrioGold. Fournir l’hôte sans https://.
(host as text, httpPath as text, catalog as text, relation as text) as table =>
let
    Source = Databricks.Catalogs(host, httpPath, [Catalog=catalog, Database=null]),
    Catalogue = Source{[Name=catalog, Kind="Database"]}[Data],
    Gold = Catalogue{[Name="frio_gold", Kind="Schema"]}[Data],
    Resultat = Gold{[Name=relation]}[Data]
in
    Resultat
