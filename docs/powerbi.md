# Exploiter les exports VigieSAN dans Power BI Desktop

VigieSAN g?n?re localement cinq CSV UTF-8 avec BOM et un classeur `vigiesan_powerbi.xlsx` contenant les m?mes cinq feuilles. Utilisez le bouton **Exporter pour Power BI** dans **Audit et export ? Power BI**. Les fichiers sont ?crits dans `exports/` et sont ignor?s par Git. Il n?y a pas de connexion Power BI Service ni de transfert cloud configur?.

## Tables et champs

Les champs refl?tent les donn?es disponibles au moment de l?export. Certains champs sont absents selon l?origine des lignes; Power BI les affichera alors comme vides.

| Table | Contenu et champs fr?quents | Origine |
|---|---|---|
| `Tickets` | `ticket`, `date`, `asset`, `observation`, `status`, `origin` | Historique MCP local ou exemple marqu? **SIMUL?** |
| `Feedback` | `rating`, `comment`, `origin` | `logs/feedback.jsonl`, ou exemples **SIMUL?** |
| `Evaluation` | `question`, `langue`, `statut`, `ok`, `origin` | `eval_results.json`, ou exemple **SIMUL?** |
| `Audit` | `groups`, `status`, `action`, `origin` | `logs/audit.jsonl`, ou exemple **SIMUL?** |
| `Simulated_series` | `day`, `free_capacity_pct`, `origin` | S?rie de d?monstration synth?tique, toujours simul?e |

Les enregistrements d?exemple sont ins?r?s lorsque la table correspondante est vide, pour rendre l?aper?u exploitable. Ils sont explicitement ?tiquet?s `SIMUL?`. Les valeurs de `origin` de l?historique des tickets sont aussi ?tiquet?es comme donn?es d?exemple du manuel.

## Importer et mod?liser

Dans Power BI Desktop, choisissez **Obtenir les donn?es ? Texte/CSV** pour les fichiers voulus ou importez le classeur Excel. Les cinq tables ne garantissent pas une cl? commune; ne cr?ez pas de relation automatique sur des noms de colonnes semblables. Gardez `ticket` et `asset` comme identifiants textuels. `groups`, lorsqu?il est pr?sent, est une liste s?rialis?e en texte JSON. S?parez les donn?es r?elles et simul?es ? l?aide de `origin`, et filtrez `SIMUL?` avant de calculer des indicateurs de production.

## Trois visuels utiles

1. **Tickets par date et ?quipement** : nombre de `ticket`, axe date, l?gende `asset`; afficher `origin` comme filtre.
2. **R?sultats d??valuation par langue et statut** : compter `ok` ou `statut`, avec un filtre sur `origin`; comparer les langues seulement lorsque `langue` est renseign?e.
3. **Capacit? libre (SIMUL?)** : `free_capacity_pct` par `day` dans `Simulated_series`. Garder ? SIMUL? ? dans le titre et ne pas pr?senter la tendance comme une pr?vision mesur?e.

Les exports d?audit, de feedback et les questions peuvent contenir des informations internes. Stockez-les uniquement dans un emplacement autoris? et ne publiez pas les CSV ou le classeur.
