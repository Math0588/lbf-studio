# Écriture quotidienne : l'essentiel (à lire seul, pour économiser les jetons)

Format « Dans cette ville » (narrateur sans prénom, « moi »), 3 épisodes par jour, 3 villes différentes.
Modèle à imiter : `content/scripts/claude/lot_2026-12-01.py`. Contrôle : `python -m tools.ecrire_v6 <lot>` puis `--write`.

- Sujet : un moment réel et très connu du politicien (buzz récent ou culte), une phrase « fait » sourcée (2 sources).
  Priorité aux phrases cultes que tout le monde connaît déjà (nos chiffres : « Ça m'en touche une », « Lâchez-moi
  les baskets », « Je bats n'importe qui » ≈ 1 200 vues ; sujets moins connus ≈ 200). Le titre = la phrase culte.
- Accroche ≤ 14 mots : « Dans cette ville, [loi absurde] est interdit / obligatoire. » + panneau de la loi.
- Mot-gag dès les 3 premières phrases, puis ≥ 6 fois. « Pourquoi ? » avant la 8e phrase. « Puis le maire annonce le
  pire ». « Tout le monde était cuit. Sauf moi. J'avais un plan. » « Puis X. Puis Y. Puis Z. » Compteurs chiffrés.
  La loi se retourne contre le maire. « Partie 2 : … ». Partage : « ton pote qui … » (le travers du politicien).
- Humour (méthode Carlin) : une vanne par phrase, liste qui va trop loin, logique poussée à l'absurde, gros mot en
  chute, réplique sèche ; vie de tous les jours (loyer, Uber Eats, Netflix, McDo, essence, Parcoursup, PSG, TikTok) ;
  insultes visant le politicien dans son rôle public (bouffon, tocard, guignol), jamais un groupe.
- Actions à l'image : au moins une `action="explosion"` et une humiliation du maire (`fuite`, `poursuite`, `envol`,
  `chute`). Plans variés. Pas d'animaux. Pas de prénom de héros.
- Interdit : handicap, trouble de la parole, santé, physique, âge, origine, religion, sexualité, sexuel sur une
  personne réelle, vie privée, justice et affaires, fausse citation présentée comme réelle, appel à voter, violence
  réelle, moquerie des électeurs.
- 130 à 225 mots, 16 à 34 phrases, ≤ 18 mots par phrase.
- Passe « punch-up » avant `--write` (skills style-bill-hicks, style-bill-maher, style-colin-quinn, salle des auteurs) :
  1. Prendre sa phrase au mot et la pousser jusqu'au bout : elle devient la loi, la ville l'applique à la lettre, et
     c'est elle qui l'humilie. Chaque « 1 semaine plus tard » est pire et plus visuel que le précédent.
  2. Collision de registres : un mot de ministre, puis la chute crue (« réforme structurelle… il se chie dessus »).
  3. Précis, jamais vague : objets, marques, chiffres (« douze mille caddies », « quatre centimes »).
  4. Le mot qui fait rire en dernier, punch court après un setup long ; une 2e petite vanne (tag) sur les 3 meilleures.
  5. Liste de 3 : deux exemples normaux, le 3e qui part en vrille.
  6. Test des 3 publics (10 s chacun, dans ta tête) : l'ado qui scrolle (à quelle phrase il swipe ?), le blasé (« vu
     venir »), le fan du politicien (« c'est faux ou hors limite ? »). Réécrire chaque phrase qui fait swiper.
  7. Passe « boucles » (skill story-loop) : chaque phrase ouvre une question ou répond en en rouvrant une ; jamais une
     phrase qui ferme sans rouvrir (sauf la chute finale). Réécrire chaque phrase « fermée » (conséquence pire,
     chiffre qui grimpe, objet planté, réaction annoncée).
- Champ `ouvertures` : 3 textes d'ouverture (≤ 7 mots, écran du tout début) — une question, un chiffre/enjeu, une
  contradiction. La 1re est publiée ; les 2 autres partent en trial reels pour comparer (vues, partages, enregistrements).
