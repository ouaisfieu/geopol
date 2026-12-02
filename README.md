# Géopol, atlas critique du monde au 1er décembre 2026

Site statique en français : un état du monde à date fixe, des outils pour le lire et un cours d'introduction à la géopolitique. Le regard est situé en Belgique.

En ligne (après activation de GitHub Pages) : https://ouaisfieu.github.io/geopol/

## Contenu

- **Le monde** : Moyen-Orient et Ormuz, Europe et Ukraine, États-Unis, Indo-Pacifique, Afrique, Amériques.
- **Forces de fond** : énergie et détroits, nucléaire et réarmement, économie et commerce, technologie et IA, climat, santé et migrations, démocratie et élections.
- **Belgique** : la Belgique dans le monde (Euroclear, Anvers, énergie, défense) et la politique belge (crise budgétaire de l'automne 2026).
- **Apprendre** : un cours en sept modules (définitions, théories, acteurs, méthode et cartes, études de cas, biais, sources).
- **Outils** : atlas à calques, chiffres clés, agenda des échéances avec compte à rebours, chronologie filtrable, scénarios 2027 recalculables, registre de vérification, quiz, glossaire, recherche plein texte.

Chaque chiffre important porte un statut de vérification : confirmé, nuancé, corrigé, non vérifié ou mis à jour le 2 décembre.

## Publier avec GitHub Pages

Le site est déjà construit à la racine du dépôt. Dans **Settings → Pages**, choisir **Deploy from a branch**, branche `main`, dossier `/ (root)`. Le fichier `.nojekyll` désactive le traitement Jekyll.

## Modifier le site

Les sources sont dans `_src/` :

- `_src/content/` : une page par fichier, en HTML, précédée d'un en-tête JSON (titre, description, repères chiffrés, carte, sources) ;
- `_src/data/` : agenda, chronologie, scénarios, registre de vérification, glossaire, quiz ;
- `_src/charts.py` : les graphiques, générés en SVG à la construction ;
- `_src/build.py` : le générateur.

Dans les pages, quelques marqueurs sont remplacés à la construction : `{root}` (chemin relatif vers la racine), `[[ok]]`, `[[nu]]`, `[[ko]]`, `[[nv]]`, `[[new]]` (pastilles de vérification), `<!--chart:id-->`, `<!--plate:id-->` et `<!--include:id-->`.

Pour reconstruire (Python 3 et `pycountry` requis) :

```sh
pip install pycountry
python3 _src/build.py
```

Les cartes utilisent D3, d3-geo-projection et topojson-client, fournis dans `assets/vendor/`, et des fonds Natural Earth simplifiés dans `assets/data/`. Aucune dépendance externe n'est chargée au runtime.

## Licence

Textes, cartes et graphiques : [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.fr). Fonds de carte Natural Earth : domaine public. Polices Archivo et Source Serif 4 : SIL Open Font License. Bibliothèques D3 et topojson : licence ISC.

Textes rédigés par Claude (Anthropic) à partir d'un dossier de recherche et de sources publiques. Signalez les erreurs dans les *issues*.
