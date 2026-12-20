# Écriture quotidienne : l'essentiel (à lire seul, pour économiser les jetons)

**Format « histoire »** (depuis le 20/12). Le format court « Si X était maire » est abandonné : « ça va trop vide
les vidéos, pk c tjrs le même scénario, et ya tjrs un truc qui explose ». Modèle : une ville racontée comme une
série (« Lisnardville, partie 1 »), où **chaque plan montre ce que dit la voix** et où de **vrais repères datés et
sourcés** s'affichent sur de grands panneaux. Exemple à imiter : `content/scripts/claude/histoire_2026-12-20.py`.
Contrôle : `python -m tools.ecrire_histoire <lot>` puis `--write`. Lots nommés `histoire_AAAA-MM-JJ.py`.
3 épisodes par jour, 3 villes différentes. Fonction `H(texte, image, bulle=, badge=, fait=, panneau=, params=,
visage=, ecran=, qui=)`.

## Sujet et vrais repères
- 2 à 4 **vrais faits** récents du politicien (annonce, chiffre, vote, déclaration publique), chacun dans `faits` :
  `{"fait": phrase exacte et datée, "source": URL, "repere": texte court de la légende}`. 2 sources concordantes
  (la 2e en commentaire du lot). Les chiffres d'un panneau doivent figurer dans `fait` (contrôlé).
- Panneau (`image="fait"`, `fait="clé"`, `panneau={titre, lignes, chiffre, detail}`) : titre ≤ 24 signes (la date),
  ≤ 3 lignes ≤ 26, chiffre ≤ 16 (le nombre choc), détail ≤ 28. La source s'ajoute seule.
- La voix dit le fait sans le déformer ; le reste est une fiction évidente qui pousse le vrai fait à l'absurde.

## Une image par réplique (champ `image`)
`fait` · `perso` (habitant en gros plan, avec bulle) · `maire` (à sa tribune, bulle possible) · `rival` (maire de
la ville d'à côté : sa vraie position, `"rival": "<ville>"`) · `foule` (`ecran=` sur les pancartes) · `ville` (plan
aérien, plutôt la fin) · `objet:<nom>` · `lieu:<nom>`.
- Objets : boussole, horloge (heure, vite), eolienne, centrale, panneau_solaire, pylones, ampoule, bougies, urne,
  billets (texte), piece, calendrier (mois, jour, annee), valise, cartons (texte), fusee, ovni, hemicycle,
  plateau_tv, tableau (lignes), telephone (lignes ≤ 12 signes), caddie (prix), trophee (texte), micro, travaux (texte).
- Lieux : rue, boulangerie, guichet (`ecran=` sur la façade, longue file), assemblee, plateau_tv (`ecran=`), ecole (`ecran=` au tableau), chantier, place.
- Au moins 3 objets ou lieux différents ; jamais la même image 3 fois de suite. Choisis l'objet qui ILLUSTRE la
  phrase mot pour mot (« il ne sait plus où il va » → boussole ; « il part en vacances » → valise).
- 2 à 6 bulles (≤ 40 signes) : ce que disent les gens (« QUELQU'UN A UN CHARGEUR ? »), jamais une fausse citation
  du vrai politicien.

## Varier, toujours (contrôlé)
- `trame` différente des 2 derniers épisodes : panne (la ville en crise), duel (contre la ville d'à côté), journal
  (une journée racontée heure par heure), journee (un habitant), promesse (une vraie promesse appliquée à la
  lettre), avant_apres, vote (un vote local qui dérape), enquete, chantier, visite (le maire reçoit quelqu'un).
- `fin` différente des 2 derniers : question, rappel (un détail du début revient), a_suivre (« partie 2 » promise),
  retournement, image (un plan final qui dit tout), explosion (au plus 1 fin sur 8 ; sinon aucune explosion).
- Interdit (ancien format) : « Mais sa loi est claire », « qui explose », le trio chauffeur de bus/boulangère/prof,
  la loi qui se retourne systématiquement contre le maire.
- `serie` + `partie` : on numérote les parties par ville (lire le dernier épisode de la ville dans la banque).

## Forme
- 10 à 20 répliques, 100 à 200 mots (40-75 s), ≤ 18 mots par phrase ; 1re phrase ≤ 18 mots qui pose la situation
  absurde de la ville (on comprend QUI et QUOI sans le son).
- `question` : une question au public, posée par la dernière réplique (« Et toi, tu … ? »).
- Humour : précis (chiffres, objets, heures), mot drôle en dernier ; vise le politicien dans son rôle public.
- Pas d'animaux. Pas de prénom de héros.
- Interdit : handicap, trouble de la parole, santé, physique, âge, origine, religion, sexualité, sexuel sur une
  personne réelle, vie privée, justice et affaires, fausse citation présentée comme réelle, appel à voter, violence
  réelle, moquerie des électeurs ou d'un groupe. Durif : son personnage public seulement.
- Test avant `--write` : pour chaque réplique, qu'est-ce qu'on VOIT ? Un ado sans le son comprend-il l'histoire ?
