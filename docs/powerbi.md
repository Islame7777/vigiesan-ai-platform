# Utiliser les exports VigieSAN dans Power BI

Le bouton **Exporter pour Power BI** produit cinq CSV UTF-8 et un classeur Excel dans `exports/` : tickets, feedback, évaluation, audit et série de capacité simulée. Les CSV et le classeur sont générés localement. Aucune intégration cloud n’est configurée.

## Import

Dans Power BI Desktop, choisissez **Obtenir les données → Texte/CSV** pour chaque fichier, ou importez `vigiesan_powerbi.xlsx` comme classeur Excel. Les fichiers d’audit et de feedback sont lus en lecture seule depuis `logs/`; ils sont vides si aucun événement local n’a été écrit. Les tickets d’exemple sont des données fictives reprises du manuel. Les exports ne sont pas destinés à être commités.

## Modèle conseillé

- Garder `tickets.ticket` et `audit.cited` comme identifiants textuels.
- Relier l’évaluation aux tickets uniquement par équipement ou code si ces champs sont présents; les jeux actuels ne garantissent pas une clé commune.
- Traiter `simulated_series.origin` comme une dimension obligatoire et exclure ces lignes des indicateurs de production.
- Les évaluations existantes n’incluent pas toutes une langue; les valeurs absentes restent vides.

## Visuels proposés

1. Nombre de tickets par date et équipement, avec le filtre `origin` visible.
2. Résultats d’évaluation par statut et langue, en excluant les lignes sans langue des comparaisons linguistiques.
3. Tendance de capacité libre pour la table `simulated_series`, avec un titre explicite **SIMULÉ**.

Les historiques, journaux et questions peuvent contenir des données internes. Conserver les exports dans un emplacement autorisé et ne pas les publier.
