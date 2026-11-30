# Grille virale : ce que chaque épisode « Dans cette ville » doit cocher

Toujours le format v6 « Dans cette ville » (docs/RECETTE_2M.md, tiré des Reels à 2 M de vues). Par-dessus,
on suit deux dépôts publics de référence, copiés dans `.claude/skills/` (licence MIT, sections publicitaires
retirées) :

- **vyralcontent/content-skills** : `viral-instagram-reels`, `viral-hooks`, `viral-short-form`,
  `viral-captions-and-ctas` (signaux publics d'Instagram : temps de visionnage, **envois en message privé
  par personne touchée**, puis likes ; falaise des 3 secondes ; originalité ; légende = référencement).
- **rediumvex/viral-hooks-skill** : `viral-hooks-100` (100 formules d'accroche, 10 leviers psychologiques).
- **Ootto-AI/claude-virality-skill** : `virality` (262 Reels, 3,5 M de vues comparés image par image : l'image 0
  bouge déjà, un truc énorme arrive avant 3 s, la phrase-choc tombe vers 1,2-1,6 s mot à mot, 1er mot dit avant
  0,5 s, ça marche son coupé, chaque phrase a son image, on varie l'angle d'un épisode à l'autre).

Aucun dépôt ne garantit 100 % de viralité (ils le disent eux-mêmes : « pattern-matching, not prediction »).
On empile les chances, puis on mesure (voir « Boucle de mesure »).

## Contrôlé automatiquement (`tools/ecrire_v6.py` → `grille()` + `viral_lint._check_v6`)

| Règle | Pourquoi (source) |
|---|---|
| Accroche ≤ 14 mots : la loi absurde + l'enjeu, dès la 1re phrase | falaise des 3 s, accroche verbale 5-10 mots (viral-hooks/three-layer-hook) |
| 1re image : la loi en 3-7 mots à l'écran (`hook_overlay` = texte du panneau), lisible son coupé | couche texte de l'accroche, spectateurs sans son (reels-hook) |
| Le panneau de la loi **tombe du ciel et s'écrase** à 0,4 s (événement `drop`), impact sonore calé dessus ; la voix démarre avant 0,5 s | « something extraordinary before 3 s », « frame 0 already moving » (virality) |
| Mot-gag dans les 3 premières phrases, puis ≥ 5 fois | refrain des Reels à 2 M |
| Boucle ouverte « Pourquoi ? » avant la 8e phrase, fermée par le vrai moment | open loops (viral-short-form/retention) |
| Relance au milieu : « Puis le maire annonce le pire » | re-hook the middle (retention) |
| Pivot « Sauf moi. J'avais un plan. » + rafale « Puis… Puis… Puis… » | escalade → payoff (retention) |
| Une image par phrase (changement de plan toutes les 2-3 s) | pattern resets (retention) |
| Compteurs chiffrés dans le final, la loi se retourne contre le maire | payoff visible, chute citée en commentaire |
| « Partie 2 : … » puis **un seul appel : « Envoie ça à ton pote qui … »** (voix + écran) | les envois privés pèsent 3 à 5 fois un like ; appel nominatif (sends-playbook) |
| Légende : nom du politicien + la loi en 1re ligne, même appel au partage, 5 hashtags max | légende = référencement, hashtags plafonnés (caption-and-search) |
| 130 à 225 mots, 16 à 34 phrases, voix ≤ 74 s | durée des Reels à 2 M (75-91 s), QA ≤ 90 s |

## À juger par l'auteur (Claude) avant d'écrire

1. Trois lois candidates par sujet ; garder celle qu'on comprend en 2 s et qui donne envie de voir la suite.
2. Le partage : on doit pouvoir **nommer la personne** à qui l'envoyer (« ton pote qui répond for sure à tout »).
   Le travers visé est celui du politicien, jamais un groupe de gens.
3. Le plan du narrateur est malin et logique ; le retournement est la phrase qu'on citera en commentaire.
4. Tout le monde peut comprendre sans connaître l'actu (le fait réel tient en une phrase).

## Humour : beaucoup plus drôle, décalé, absurde, provocateur (consigne du propriétaire, 30/11)

- **Une vanne par phrase.** Une phrase qui ne fait pas rire sert à préparer la suivante, sinon on la coupe.
- **Escalade absurde.** Chaque élément de la liste va plus loin que le précédent, le dernier est surréaliste
  (« Ta retraite ? Traverse la rue. Jusqu'à soixante-dix ans. » ; « On l'a embauchée comme feu rouge. »).
- **Décalé, pince-sans-rire.** Le narrateur raconte l'énorme comme une évidence ; détails précis et chiffrés
  (« cinquante mille bonbons », « six cents pouf »), objets du quotidien détournés.
- **Provocateur à mort, mais sur la bonne cible.** On tape fort sur le politicien et son parti : leurs travers
  publics, leurs slogans, leurs promesses, leur ego, leurs méthodes (49.3, exclusions, programme vide,
  ravalement d'image, discours fleuves, quatrième candidature…). Chute humiliante pour le maire, prise à son
  propre piège. Jamais sur les électeurs ni un groupe de gens.
- **Rappels** : une vanne du début revient à la fin (l'amende du trottoir que le maire finit par payer).
- **Grand public, jamais niche** : un ado de 15 ans qui ne suit pas la politique doit tout comprendre. Les traits
  les plus connus du politicien (Macron : arrogance, riches, retraites, 49.3, « en même temps » ; Mélenchon : il
  crie, il s'énerve contre les médias, quatrième candidature ; Bardella : TikTok, gendre idéal, réponses vides ;
  Marine : le nom Le Pen, la flamme, le relookage) et la vie de tous les jours (Netflix, Uber Eats, McDo, loyer,
  plein d'essence, Parcoursup, bac, PSG, TikTok, groupe WhatsApp de la famille). Pas de détail d'initié.
- **Plus de héros nommé** (consigne du 30/11) : pas d'« Enzo », pas de carte prénom ; le narrateur dit « moi ».
- **Méthode Carlin** (`.claude/skills/style-george-carlin`, MIT) : la liste qui va beaucoup trop loin, la logique
  poussée jusqu'à l'absurde, phrases courtes et sèches, collision de registres (« start-up nation » tatoué sur le
  front de mamie), gros mot en chute, réplique sèche après la grosse escalade, on tape toujours vers le haut.
  Insultes visant le politicien dans son rôle public (bouffon, tocard, mégaphone sur pattes), jamais un groupe.
- **De vraies actions à l'image** : `action="explosion|fuite|poursuite|envol|chute"` dans `L(...)` ; au moins une
  explosion (boule de feu, débris, secousse, flash, son) et une humiliation physique du maire (fuite, poursuite,
  chute) par épisode.
- **Pas d'animaux** (consigne du propriétaire, 30/11) : des humains, des situations, le maire. Refusé
  automatiquement par `grille()`.
- **Osé, vulgaire par moments** : gros mots ponctuels (« putain », « chiottes », « gueuler », « ça crame »),
  humour cru ; on se fout vraiment de leur gueule. Jamais sexuel sur une personne réelle, jamais d'insulte qui
  vise un groupe.
- **Toujours interdit**, même pour provoquer : handicap ou trouble de la parole, santé, physique, origine,
  religion, sexualité, vie privée, justice et affaires, fausse citation présentée comme réelle, appel à voter,
  violence. La provocation vient de l'idée, pas de l'insulte.

## Boucle de mesure (à brancher)

Le diffuseur relève déjà les statistiques Instagram de chaque Reel (vues, partages, enregistrements,
temps de visionnage, taux de passage) dans `lbf-diffusion/state/metrics.json`, mais Meta refuse l'accès
(« Application does not have permission »). Il faut régénérer le jeton avec la permission des statistiques
(`instagram_business_manage_insights`). Dès que les chiffres arrivent, l'écriture quotidienne reprend les
sujets, les maires et les lois qui ont fait le plus de partages par personne touchée, et abandonne le reste.
