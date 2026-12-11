# Écriture quotidienne : l'essentiel (à lire seul, pour économiser les jetons)

**Format court « Si X était maire »** (depuis le 11/12 ; l'ancien format long « Dans cette ville » est abandonné :
« vidéos nulles, on comprend rien à l'histoire, l'intro n'a aucun sens »). 3 épisodes par jour, 3 villes différentes.
Modèle à imiter : `content/scripts/claude/lot_2026-12-11_court.py`. Contrôle : `python -m tools.ecrire_v6 <lot>` puis
`--write`. Chaque épisode a `"format": "court"`, `"id"` en `xxx-v1NN` (série courte), un `"tenue"` et `"mot_gag"`.

- Sujet : un moment réel et très connu du politicien (buzz récent ou phrase culte), une phrase « fait » sourcée
  (2 sources). Le titre = la phrase culte ou le surnom.
- 1re phrase (≤ 16 mots) : « Si <Nom> était maire, <loi absurde tirée de sa phrase>. » + `gags=["panneau:LA LOI"]`.
  À l'image dès la 1re seconde, en gros : « SI <NOM> ÉTAIT MAIRE » + la loi. Le spectateur sait QUI et QUOI.
- 2e ou 3e phrase : « Pourquoi ? » + le vrai fait (exactement `sujet.fait`).
- **Ce qu'on entend, on le voit.** Toute la ville porte l'objet du mot-gag (`"tenue"` : couronne, couronne_carton,
  cravate, haut_de_forme, lunettes_soleil, casque_vr). Chaque réplique a quelque chose à l'image qui la montre
  (carte, écran, panneau/affiche, objet tenu, action) ou dit le mot-gag. Jamais une blague qu'on ne peut pas montrer
  (pas de « Burger King », « galette », « Uber Eats » si rien ne les montre).
- **Une seule idée**, pas une liste de petites vannes : la loi → 3 conséquences de plus en plus grosses (gens
  ordinaires : chauffeur de bus, boulangère, prof, flic) → la loi se retourne contre le maire → chute (au moins une
  `action="explosion"` ou une humiliation `fuite`/`poursuite`/`envol`/`chute`).
- 8 à 14 répliques, 70 à 125 mots en tout (25-40 s), ≤ 14 mots par phrase, mot-gag dit au moins 3 fois.
- `partage` : « ton pote qui … » (le travers du politicien), dit à la fin.
- Humour : une vanne par phrase, précise (objets, chiffres), mot drôle en dernier ; registre ministre puis chute
  crue ; insultes visant le politicien dans son rôle public (bouffon, guignol), jamais un groupe.
- Pas d'animaux. Pas de prénom de héros.
- Interdit : handicap, trouble de la parole, santé, physique, âge, origine, religion, sexualité, sexuel sur une
  personne réelle, vie privée, justice et affaires, fausse citation présentée comme réelle, appel à voter, violence
  réelle, moquerie des électeurs. Durif : son personnage public (titres autoproclamés, ovnis, candidature) seulement.
- Test avant `--write` : un ado qui découvre la vidéo SANS LE SON comprend-il en 2 s de quoi ça parle ? Chaque
  phrase : qu'est-ce qu'on voit pendant qu'elle est dite ? Si rien, la couper.
