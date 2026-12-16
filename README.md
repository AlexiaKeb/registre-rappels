# Registre des rappels produits

Registre consultable de tous les produits rappelés en France (alimentaires et manufacturés), d'après les données publiques [RappelConso](https://rappel.conso.gouv.fr/) publiées sur [data.economie.gouv.fr](https://data.economie.gouv.fr/explore/dataset/rappelconso-v2-gtin-espaces/).

**Site :** https://alexiakeb.github.io/registre-rappels/

## Fonctionnement

- `index.html` : la page (recherche, filtres par catégorie, année et risque, fiche détaillée avec photo).
- `scripts/sync.py` : télécharge les rappels et écrit `rappels.json` et `meta.json`.
- `.github/workflows/maj.yml` : GitHub Actions lance le script chaque matin et enregistre les nouvelles données. On peut aussi le lancer à la main depuis l'onglet **Actions** › **Mise à jour des rappels** › **Run workflow**.

Les photos sont chargées directement depuis le site rappel.conso.gouv.fr.

Les informations officielles font foi : consultez toujours la fiche RappelConso avant d'agir.
