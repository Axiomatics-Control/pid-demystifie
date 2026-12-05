# Le PID démystifié — consignes pour Claude

Application pédagogique de régulation PID (PWA) publiée par GitHub Pages depuis la branche
`main`, dossier racine : https://axiomatics-control.github.io/pid-demystifie/
Propriétaire : Ahmeth (AXIOMATICS CONTROL). Langue de l'interface et des échanges : français.

## Organisation

- `source/index.src.html` : la page (HTML, CSS, JS). Repères : `<!--HEAD-->`, `<!--APPJS-->`, `//@@ENGINE@@`.
- `source/engine.js` : moteur de simulation (procédés four, moteur, cuve ; PID forme standard,
  filtre de D, D sur la mesure, saturation, anti-windup, bruit) et indicateurs. Utilisable sous Node
  (`require('./engine.js')`) pour vérifier les défis.
- `source/FB_PID_Pedago.scl` : bloc SCL du chapitre 9 ; il doit rester identique au calcul de `engine.js`.
- `source/release.json` : version courante, date, notes, historique.
- `source/build.py` : génère la racine (index.html, sw.js, manifest, version.json, README.md) et
  `source/artifact.html` (version pour l'artifact claude.ai, sans service worker).
- `icons/`, `fonts/` : fichiers statiques, polices embarquées pour le hors ligne.
- Racine : fichiers générés. Ne jamais les modifier à la main, toujours passer par `build.py`.

## Attention : même domaine que l'Atelier conception BT

L'Atelier conception BT est publié sur le même domaine (axiomatics-control.github.io/atelier-conception-bt/).
- L'`id` du manifeste doit rester `/pid-demystifie/`. Jamais `./` : Chrome et Edge le résolvent à la racine
  du domaine, ce qui donne le même identifiant que l'Atelier et fait remplacer une appli par l'autre.
- Le service worker ne supprime que les caches `pid-*` : les caches de l'Atelier (`atelier-*`) sont sur la même origine.
- Le localStorage est partagé entre les deux applis : préfixer les clés (`pid-…`).

## Publier une mise à jour

1. Modifier les fichiers de `source/`.
2. Incrémenter `version` dans `source/release.json` (X.Y.Z : Z correction, Y nouveauté, X refonte),
   mettre la date du jour et 1 à 4 notes courtes en français, lisibles par l'utilisateur.
   Déplacer l'ancienne version en tête de `history`.
3. `python3 source/build.py`
4. Vérifier : scripts sans erreur (Playwright si disponible), défis toujours faisables
   (simulations Node avec `engine.js`) quand le moteur ou les défis changent.
5. Commit puis `git push` sur `main`. GitHub Pages publie en 1 à 2 minutes.
6. Sur chaque appareil, l'application télécharge la version en arrière-plan puis affiche
   « Mise à jour disponible » avec le bouton « Mettre à jour ».
7. Si la page change, republier aussi `source/artifact.html` dans l'artifact claude.ai
   « Le PID démystifié » (slug 7fb65488-f609-438e-9723-4ec548a8c36d).

Sans changement de version dans `release.json`, aucun bandeau n'est proposé ; le service worker
change quand même de cache dès qu'un fichier change, donc toujours incrémenter la version.
