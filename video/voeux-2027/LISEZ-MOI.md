# Film de vœux 2027 et félicitations aux certifiés

Un seul travelling, de la nuit au lever du jour, en 1920 × 1080 et en 1080 × 1920. Durée : 89 secondes.
Les deux formats partagent la même narration, la même musique et le même code.

- `plan.json` : début de chaque prise de voix, sous-titres et durée totale.
- `certifies.json` : noms affichés, vérifiés en base. Ignoré par git, comme `voix/` et `rendu/` ; partir de `exemple.json`.
- `voix/1.mp3` à `voix/5.mp3` : narration ElevenLabs, voix « Abdou », modèle multilingue v2.
- `son.py` : musique synthétisée, mixage et fichier de sous-titres `.srt`.

```bash
python3 son.py                                  # d'abord le son
node rendre.mjs paysage --apercu 5,33,60        # contrôler quelques instants
node rendre.mjs paysage && node rendre.mjs portrait
```

Il faut Playwright avec Chromium, ffmpeg, et Python avec numpy. Polices et GSAP viennent de `../rencontre`.

Rien ne doit bouger derrière les noms : une étoile ou un confetti posé sur une lettre se lit comme un accent.

Les images suivent la voix : les diplômés doivent avoir quitté l'écran quand commence « À ceux qui n'ont pas
encore terminé », et les marcheurs ne croisent jamais la liste des noms.
