# Recette des vidéos à 2 M de vues : format v6 « Dans cette ville »

Analyse (30/11) de 3 Reels d'animation « In this town… » à environ 2 M de vues, envoyés par le propriétaire :
*saying HUSS HUSS HUSS is ILLEGAL* (91 s), *everybody is out partying, except me* (91 s) et *Hussy Potter* (75 s).
Les scripts ont été relus image par image (sous-titres incrustés). On reprend la **mécanique**, jamais le texte,
les personnages ni les images. Le sujet reste en français et politique.

## Ce qui fait les 2 M (mécaniques communes)

| # | Mécanique | Dans les vidéos | Chez nous (v6) |
|---|-----------|-----------------|----------------|
| 1 | **Loi absurde dès la 1re phrase** + enjeu perso | « In this town, saying huss is illegal. And I'm cooked. » | « Dans cette ville, [loi du maire]. Je suis cuit. » + **panneau rouge** de la loi à l'image |
| 2 | **Héros récurrent présenté par carte prénom + âge** | « EDDIE, 13 » en gros, jaune | **ENZO, 14** (sweat moutarde), le même dans chaque épisode |
| 3 | **Mot-gag répété 6 à 15 fois**, avec son bruitage | « HUSS » partout | `mot_gag` en **vert** dans les sous-titres + « pop » à chaque fois |
| 4 | **Liste en rafale** (règle de trois, escalade) | contrôle de maths ? huss. ménage ? huss. même les bébés | 3 à 5 mini-scènes d'une phrase, la dernière la plus absurde |
| 5 | **Le maire méchant, au pupitre « MAYOR »**, motif ridicule | il n'a jamais réussi, il s'est claqué un muscle | pupitre **MAIRE** ; le motif = le vrai buzz du politicien |
| 6 | **Cartes de temps** | « 1 WEEK LATER », « 6:00 PM », « TOMORROW » | carte noire « 1 SEMAINE PLUS TARD », « 18 H 00 » |
| 7 | **Conséquences en rafale** | le boulanger, les gym bros, le bus, la prof | 3 à 4 victimes de la loi, une image chacune |
| 8 | **Crise : « le pire »**, pour demain | contrôle surprise pour toute la ville | annonce du maire, échéance |
| 9 | **« Sauf moi. J'avais un plan. »** | | phrase-pivot obligatoire |
| 10 | **Tout le monde suit le héros** → la machine explose | les amendes font exploser l'imprimante | rafale + explosion (bruitage) |
| 11 | **Final énorme chiffré** | EXAM: A+, POTHOLES: 0, COLDS: 0 | cartes **compteur** vertes |
| 12 | **Retournement : la loi se retourne contre le maire** | il finit sur la Lune, seul endroit où on ne peut pas « huss » | chute = la loi ou son tic le punit |
| 13 | **Suite annoncée** | « Follow for part 2 » | « Partie 2 : … » + carte « Abonne-toi, pour la partie 2 » |
| 14 | Rythme | 48 plans en 91 s (≈ 1,9 s par plan), mot à mot jaune au centre | une image par phrase, 20 à 34 phrases, 55-80 s |
| 15 | Voix | jeune narrateur, rapide, pince-sans-rire | Gemini Charon, style « conteur TikTok » |

## Mise à jour du 30/11

Plus de héros nommé (Enzo supprimé), plus d'animaux, humour Carlin bien plus provocateur, vraies actions
(explosion, fuite, poursuite, envol, chute). Voir docs/GRILLE_VIRALE.md.

## Choix du sujet (consigne du propriétaire, 30/11)

- **À chaque fois, le sujet qui a buzzé à mort** (millions de vues, partages) sur le politicien ou le parti :
  gaffe, tic, mème, moment viral. Outil : `lbf/buzz.py` (veille automatique).
- **Des vrais faits, mais légers** : on se moque, on ne fait pas de dossier sérieux. Le fait n'est pas
  obligatoire : l'histoire peut être 100 % fiction absurde. Tout passage présenté comme réel est sourcé.
- Jamais : handicap ou trouble de la parole (ex. bégaiement), santé, origine, religion, vie privée, justice,
  ni une personne visée en ce moment par une campagne de harcèlement (on ne rajoute pas d'huile).

## Écriture (depuis le 30/11)

- **Claude écrit lui-même 3 épisodes par jour** (tâche planifiée chaque matin, 9 h 37) : recherche des moments
  qui ont buzzé, écriture au format compact dans `content/scripts/claude/lot_AAAA-MM-JJ.py`, contrôle et
  rangement avec `python -m tools.ecrire_v6 <lot> --write` (lint v6, une seule phrase « fait », citation exacte,
  ≤ 215 mots, contrôle éditorial, plan 3D). La fabrication les prend dans l'ordre d'écriture.
- L'auteur IA (Gemini) est arrêté (variable `AUTEUR_IA=true` pour le relancer).
- Voix : Qwen3-TTS (moteur de Voicebox, gratuit, sur CPU) dès que `content/voix/narrateur.wav` est choisi ;
  sinon Gemini.

## Épisodes modèles

- `bdv-v001` « Interdit de répondre » (Bardella, « nous verrons », RTL juin 2024).
- `rnv-v001` « On attend toujours Teddy » (lapin posé à Delahousse en direct sur France 2, « je n'arrivais pas
  à uriner »).

## Contrôle automatique

`viral_lint._check_v6` : 16-34 phrases, 130-215 mots, la 1re pose la loi, mot-gag ≥ 5 fois, carte nom dans les
4 premières scènes, une carte temps, un compteur dans le final, panneau de loi dans la 1re scène, et tout fait
présenté comme réel doit être sourcé.
