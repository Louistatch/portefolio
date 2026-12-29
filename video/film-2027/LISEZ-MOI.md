# Film institutionnel : fin d'année 2026, vœux 2027

87 secondes, 24 images par seconde, en 1920 × 1080 et 1080 × 1920.
Une table, une fenêtre, de l'aube au plein jour. Personne n'est représenté : seuls apparaissent
de vrais documents (certificats, livret de révision, énoncés de groupe, supports de cours),
de vrais écrans KoboCollect et la vraie page de la plateforme.

## Fabrication

| Étape | Fichier | Rôle |
|---|---|---|
| 1 | `certificats.mts` | imprime les certificats avec la fonction de la plateforme (sans la note) |
| 2 | `ecrans.mjs` | capture la page publique de la plateforme |
| 3 | `feuilles.mjs`, `textures.py` | supports de cours et carton imprimés ; bois, bande tissée, papier. Le livret et les énoncés PDF passent par `pdftoppm -r 260 -png` |
| 4 | `plateau.py`, `plateau_cam.py` | décor et prises de vue (Blender Cycles) |
| 5 | `titres.mjs` | titres et sous-titres |
| 6 | `son.py` | musique originale, ambiance, bruitages, voix, mixage, fichier `.srt` |
| 7 | `film.py` | caméra, lumière, étalonnage, montage, export |

`plan.json` est la feuille de montage : elle pilote l'image, le son et les titres.
`planche.py` fabrique une planche-contact pour le contrôle.

```
python plateau.py paysage lecon,kobo --essai     # brouillon rapide
python film.py paysage --apercu 14,30.5          # images isolées
python film.py portrait --leger                  # export WhatsApp (moins de 16 Mo)
```

Outils : `bpy`, `numpy`, `scipy`, `opencv-python`, FFmpeg, FluidSynth et la banque FluidR3 GM, Playwright.

## Ce qui reste hors du dépôt

`certifies.json` (noms), `tex/`, `voix/` et `rendu/` sont ignorés par Git.
`exemple.json` montre la forme attendue de la liste. Obtenir l'accord des personnes citées avant toute diffusion publique.
