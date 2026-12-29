# Vidéo des certificats délivrés

Verticale, 1080 × 1920, environ trente secondes pour six personnes. La durée suit le nombre de noms.

1. Copier `exemple.json` vers `certifies.json` et y mettre les prénoms, noms et dates de délivrance.
   Ce fichier est ignoré par git : les noms des étudiants n'entrent pas dans le dépôt.
2. `node rendre.mjs --apercu 5,24` pour contrôler deux instants, puis `node rendre.mjs`.
   Le résultat arrive dans `rendu/certifies.mp4`.

Il faut Playwright avec Chromium, ffmpeg, et Python avec numpy. Les polices et GSAP viennent de
`../rencontre`. Le son est synthétisé par `son.py` : aucun droit à acquitter.
