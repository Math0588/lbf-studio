# Écriture quotidienne : l'essentiel (à lire seul, pour économiser les jetons)

**Format « histoire » v8** (21/12). Demande du propriétaire : « du contenu extrêmement viral, extrêmement
intelligent », et « arrête de faire l'explosion tout le temps, on sait pas pourquoi elle est là ». Donc **aucune
explosion, jamais** (le contrôle refuse le mot). Modèle à imiter : `content/scripts/claude/histoire_2026-12-28.py`.
Contrôle : `python -m tools.ecrire_histoire <lot>` puis `--write`. Lots nommés `histoire_AAAA-MM-JJ.py`.

## Le feuilleton du jour (demande du propriétaire, 28/12 : « à partir de maintenant des partie 1, partie 2 »)
**Un lot = UNE histoire en 3 parties**, publiées le même jour à midi, 18 h et 21 h. Une seule énigme de la vie de tous les jours
(« Qui a la télécommande ? », « Qui a mangé la dernière part ? »), dans une ville ou qui passe d'une ville à l'autre.
Déjà faites : la dernière part, la télécommande, l'ascenseur (« Qui a pété ? »), l'addition (« Qui a pris le homard ? »), le voisin du dessus (« Qui tape au plafond ? »).
- **Partie 1** : l'énigme en une phrase, ça s'emballe, puis on coupe juste quand on allait savoir. **La solution est déjà à l'image**, sans
  que la voix en parle (la part rétrécit d'un plan à l'autre ; le maire est le seul assis). Elle doit vraiment y être : des gens vérifieront.
- **Partie 2** : la 1re phrase redit l'énigme (on peut arriver ici sans avoir vu la 1). Une fausse piste, un aveu, un nouveau suspect. Coupe au
  milieu d'une phrase (« Il se retourne. Et il voit… »).
- **Partie 3** : la réponse dès les premières secondes, puis pourquoi, puis un dernier retournement que personne n'attend (les piles).
  Une réplique renvoie à la partie 1 (« Tu l'as raté dans la partie un »). La réponse vise la politique du personnage, pas sa vie.
- Champs : `serie` = titre du feuilleton, `partie` = 1, 2, 3, `saga` = {"id", "titre" ≤ 26 signes, "sur": 3, "indice" (partie 1 seulement, phrase
  de la légende)}. `fin` = `a_suivre` aux parties 1 et 2, autre chose à la 3. Pas de `partage` aux parties 1 et 2 (la carte de fin annonce la
  suite). Un seul panneau de vrai fait suffit par partie. `question` des parties 1 et 2 = « À ton avis, qui… ? » (légende).
- Après `--write` : ajouter les 3 identifiants en tête de PRIORITY (`lbf/cloud_studio.py`), puis dans lbf-diffusion/state/control.json :
  les 3 à la fin de `priority` (avant glv-u07) et `{"titre", "parties": [3 identifiants]}` à la fin de `feuilletons`. La publication ne
  lance une partie 1 qu'à midi, et seulement si les trois vidéos sont prêtes ; la légende donne l'heure de la suite toute seule.
- **Pousser la curiosité à fond, sans mentir** : jamais de suite promise qui n'existe pas, de faux chiffre, de fausse urgence, de « commente OUI »
  (Instagram réduit la portée de ces appels), ni d'insulte aux électeurs d'un camp.

## Ce qui fait une bonne histoire (à vérifier avant tout le reste)
1. **Une seule idée**, qui tient en une phrase et part d'une vraie actualité (« une norme créée, deux supprimées »,
   « 98,98 %, mais où sont les autres ? »). Si l'idée a besoin d'une explication, en changer.
2. **La logique s'emballe** : chaque réplique est la conséquence de la précédente (« donc », « alors », « sauf que »),
   jamais une liste de gags interchangeables. Test : si on peut échanger deux répliques, réécrire.
3. **Un détail planté au début paie à la fin** (le pain de Mamie, le manteau du maire, le bulletin qui cale le bureau).
4. **Une phrase qu'on cite** (« On cherchait un pour cent. On en a trouvé quarante. »). Courte, symétrique, sans adjectif.
5. **Une question finale qui divise** ou qui parle de la vie du spectateur, jamais « et toi, t'en penses quoi ? ».
6. Jamais deux phrases de suite qui ferment une question sans en ouvrir une autre.
7. Le fou rire vient du sérieux : la voix raconte l'absurde comme un journal télévisé.

## Le ton (demande du propriétaire, 22/12 : « beaucoup plus provocateur, beaucoup plus drôle, des gros mots »)
Modèles : `content/scripts/claude/histoire_2026-12-22.py` et `histoire_2026-12-21c.py`.
- **Partir d'un cliché que tous les Français reconnaissent** (on râle, « c'était mieux avant », chocolatine, la raclette, la
  paperasse, l'apéro, les travaux, le beau-frère…) et l'appliquer au pied de la lettre dans la ville d'un politicien, jusqu'au délire.
- **Gros mots** : 2 à 5 par épisode, sur la chute ou dans une bulle, jamais deux de suite : bordel, putain, merde, fait chier,
  connerie, chiottes, déconner. La voix les dit en clair ; l'écran masque une lettre tout seul (sauf dans les `params` d'un objet et
  `ecran` : écrire « P*tain »). **Jamais d'insulte adressée à une vraie personne**, ni à un groupe.
- **Le politicien prend cher sur la politique** : son score, ses discours trop longs, son compromis dont personne ne veut, son micro
  qu'il ne partage pas. Une vacherie nette par épisode, appuyée sur un vrai fait affiché.
- Phrases courtes, sans adjectif, sans explication. Le mot drôle en dernier. Après une énormité, trois mots secs (« C'est bon. Ils sont français. »).
- **Distribution** : un rôle ridicule, sale, bête ou inquiétant (préhistoire, voleur, type qui fait fuir la rame…) n'est jamais
  tiré au hasard : `qui=` pour un personnage, ou pour une foule `params={"peaux": ["#F1C9A5", "#F6D7B0"], "coiffures": […],
  "tenue": "cravate"}`. La couleur de peau ne doit jamais avoir l'air d'être la blague.
- La fabrication réécoute chaque phrase avant le rendu et réenregistre celles qui sont mal dites (`lbf/oreille.py`). Dans le journal du
  passage, une ligne `[oreille] … RESTE À VÉRIFIER` veut dire : reformuler la phrase. Un groupe court et isolé (« Treize heures. ») est
  mal dit une fois sur deux : l'appuyer sur un petit mot (« à treize heures »).
- **Lire chaque phrase à voix haute** : aucune ne doit pouvoir s'entendre autrement (« la rame » s'entendait « l'Arabe », la vidéo a
  été retirée le 22/12). Vidéo finie = workflow Ecouter ; une ligne « ALERTE » interdit la publication.
- `refonte: 2` dans l'épisode = refaire une vidéo déjà fabriquée (elle remplace l'ancienne dans la réserve).
- `badge` = compteur ou jour (« + 4 MILLIARDS € », « MERCREDI : 1780 ») : l'histoire se suit sans le son.
  Jamais sur la 1re réplique (il cacherait le titre). Quand le texte nomme une personne, c'est elle qu'on voit : « la maire de
  Marineville prend le micro » = image `rival`, pas `objet:micro` (une foule d'inconnus).
- La question finale met les gens dos à dos (« Et toi, tu dis pain au chocolat… ou tu dis une connerie ? »).

## Mise en scène (le montage fait 2 à 3 angles par réplique tout seul)
- La **1re réplique a toujours un `effet`**, différent de l'épisode d'avant : `tombe` (l'objet s'écrase au sol),
  `pluie:cartes|bulletins|billets|papiers`, `envol` (l'objet s'envole), `geant` (le maire géant, seulement avec `maire` ou `rival`), `course` (la foule traverse),
  `confettis`. L'effet montre l'idée de l'épisode, il n'est jamais gratuit.
- `decor` de l'épisode : `noel` (salon, sapin) ou `mairie` (salle, drapeaux) ; `resto` (bistrot) ; rien = la rue. Par réplique : `decor=""`.
- `qui` : papa (pull vert), maman, mamie, papi, petit_fils, tonton, gendre, tante, boulanger, facteur, agent, comptable, eleve, touriste, breton.
- `geste` : ce que fait le personnage (point, shrug, arms_up, wave, lean, bow, cross_arms, cheer, shake, panic…).
  `entre="gauche|droite"` : il arrive en marchant. `seul=True` : personne derrière (sur un objet : aucun voisin, ou seulement `qui=`). `vide=True` : tribune sans maire.
- `partage` : à qui l'envoyer, ≤ 30 signes (« ta mamie », « l'indécis du groupe ») : affiché à la fin et dans la légende.

`H(texte, image, bulle=, badge=, fait=, panneau=, params=, visage=, ecran=, qui=, effet=, geste=, entre=, seul=, vide=, decor=)`

## Sujet et vrais repères
- 1 à 4 **vrais faits** récents du politicien par partie (annonce, chiffre, vote, déclaration publique), chacun dans `faits` :
  `{"fait": phrase exacte et datée, "source": URL, "repere": texte court de la légende}`. 2 sources concordantes
  (la 2e en commentaire du lot). Les chiffres d'un panneau doivent figurer dans `fait` (contrôlé).
- Panneau (`image="fait"`, `fait="clé"`, `panneau={titre, lignes, chiffre, detail}`) : titre ≤ 24 signes (la date),
  ≤ 3 lignes ≤ 26, chiffre ≤ 16 (le nombre choc), détail ≤ 28. La source s'ajoute seule.
  Textes sur les objets : le validateur refuse ce qui serait coupé à l'image (addition : titre ≤ 18, lignes ≤ 20, total ≤ 16 ; tableau ≤ 22 ; écran du JT ≤ 28).
- La voix dit le fait sans le déformer ; le reste est une fiction évidente qui pousse le vrai fait à l'absurde.

## Une image par réplique (champ `image`)
`fait` · `perso` (habitant en gros plan, avec bulle) · `maire` (à sa tribune, bulle possible) · `rival` (maire de
la ville d'à côté : sa vraie position, `"rival": "<ville>"`) · `foule` (`ecran=` sur les pancartes, 14 signes, ou 2 lignes de 14) · `ville` (plan
aérien, plutôt la fin) · `objet:<nom>` · `lieu:<nom>`.
- Objets : boussole, horloge (heure, vite), eolienne, centrale, panneau_solaire, pylones, ampoule, bougies, urne,
  billets (texte), piece, calendrier (mois, jour, annee ou événement ≤ 12 signes), valise, cartons (texte), fusee, ovni, hemicycle,
  plateau_tv, tableau (lignes), telephone (lignes ≤ 12 signes), caddie (prix), trophee (texte), micro, travaux (texte),
  gateau (texte), dinde (texte), cartes (titre, nom, visage), vaisselle, feu (etat rouge/orange/vert/eteint),
  panneaux (textes, 3 au plus), addition (titre, lignes ≤ 4, total),
  rond_point (texte ≤ 14 au milieu, voitures ≤ 8, habitants ≤ 4 sur l'îlot : elles tournent sans fin ; `sortie: True` = tout le monde s'arrête et une conductrice à lunettes noires met son clignotant et s'en va), telephone aussi avec `fond`
  ("#0B5D4E" = groupe de messages), viennoiserie (texte), fromage (texte, barbele=True), bureau (texte ; cale=True : un papier sous le pied ; sinon il penche), galette (texte, part=3 : une part de 3 % en sort), caddie aussi avec voisins=3 (des habitants dedans).
- Objets du 26/12 : thermostat (`temp` 14 à 26 ; avec `seul=True` et `qui=` : la personne est de dos, face au mur), jeu (jeu de société
  géant, `texte` ≤ 14 ; `jardin: True` = des choux à la place des maisons), papier_toilette (`lignes` ≤ 3 de 12 signes imprimées dessus, ou
  `ecrin: True` + `prix` : sous cloche, comme un bijou). `lieu:reveillon` avec `params={"plat": "jeu", "texte": …}` : la famille joue.
- Objets du 28/12 : part (la dernière part ; `taille` 1 à 0, `cloche: True`, `piste: True` = traînée de miettes, `trio: [["Lundi", 0.8], …]` = trois
  assiettes), fourchette, porte (entrouverte, lumière derrière), endive, telecommande (`tas: 11` = le tiroir ; `dos: True` + `piles: False` = il manque les
  piles), tele (`maire: True` = le maire parle dedans ; ou `texte` + `fond` + `chaine`).
- `lieu:canape` = le salon : `params={"assis": [gauche, milieu, droite], "debout": [...], "focus": qui on montre de près, "visages": {qui: visage},
  "gestes": {qui: geste}}` ; "maire" peut s'asseoir ; `fouille`, `ministre` (un Premier ministre sous le coussin), `candidats` (tous sur le canapé),
  `telecommande` (restée sur le coussin), `serre: True` = directement sur le visage.
- Lieux : rue, boulangerie, guichet (`ecran=` sur la façade, 16 signes, longue file), assemblee, plateau_tv (`ecran=`), ecole (`ecran=` au tableau), chantier, place,
  reveillon (la famille à table ; params={"plat": "galette"} : la galette des rois à la place de la dinde).
- Hologrammes (25/12) : `params={"holo": True}` sur `perso`, `maire` ou `foule` = bleu, translucide ; `perso` avec
  `params={"double": True}` = lui en vrai à côté de son hologramme.
- `perso` : `params={"table": True}` = il est sous la table (`"butin": True` : avec les hôtels et les liasses qu'il a cachés) ; `params={"tenue": "couronne_carton"}` = il porte la couronne.
- Au moins 3 objets ou lieux différents ; jamais la même image 3 fois de suite. Choisis l'objet qui ILLUSTRE la
  phrase mot pour mot (« il ne sait plus où il va » → boussole ; « il part en vacances » → valise).
- 2 à 6 bulles (≤ 40 signes) : ce que disent les gens (« QUELQU'UN A UN CHARGEUR ? »), jamais une fausse citation
  du vrai politicien.

## Varier, toujours (contrôlé)
- `trame` différente des 2 derniers épisodes : panne (la ville en crise), duel (contre la ville d'à côté), journal
  (une journée racontée heure par heure), journee (un habitant), promesse (une vraie promesse appliquée à la
  lettre), avant_apres, vote (un vote local qui dérape), enquete, chantier, visite (le maire reçoit quelqu'un).
- `fin` différente des 2 derniers : question, rappel (un détail du début revient), a_suivre (« partie 2 » promise),
  retournement, image (un plan final qui dit tout), boucle (la dernière phrase ramène à la première).
- Interdit (ancien format) : « Mais sa loi est claire », « qui explose », le trio chauffeur de bus/boulangère/prof,
  la loi qui se retourne systématiquement contre le maire.
- `serie` + `partie` : le titre du feuilleton et sa partie (1 à 3).

## Forme
- 10 à 20 répliques, 100 à 200 mots (40-75 s), ≤ 18 mots par phrase ; 1re phrase ≤ 18 mots qui pose la situation
  absurde de la ville (on comprend QUI et QUOI sans le son).
- Ascenseur (29/12) : `lieu:ascenseur` (cabine coincée entre deux étages ; params `dedans` [5 habitants], `focus` = celui qui parle, passe devant,
  `visages`, `gestes`, `etage`, `nuage` 0-3, `serre`), `objet:ascenseur` (`texte` ≤ 5, `panne` ≤ 18, `ouvert`, `dedans`), `objet:boutons` (`allume`),
  `objet:boite` (`ouvert`, `etiquette` 2 × 16), `objet:chou` (`drapeau`, `jardin` + `texte` ≤ 16), `decor="ascenseur"` pour `perso`, `qui="reparateur"`,
  `effet="secousse"` (tout s'arrête d'un coup, l'image tremble).
- Restaurant (30/12) : `lieu:restaurant` (table de six vue par le bout ; params `assis` [6 habitants : 2 devant, 2 au milieu, 2 au bout], `focus`, `visages`,
  `gestes`, `serre`, `serveur: True` (debout derrière la chaise de papa), `vide` (la chaise vide de…), `sans_pain`, `assiette: True` = gros plan sur la salade
  du comptable et sa pince), `objet:homard` (`saladier: True` = il est dans la salade ; `piste: True` = la pince et la mayonnaise sous la table, `chaise: True` =
  elle s'arrête à des chaussures), `objet:porte` avec `texte` ≤ 10 (« TOILETTES », verrou rouge ; `angle: 0` = fermée), `addition` avec `libelle` à la place de
  TOTAL, `decor="resto"`, `qui="serveur"`, `effet="glisse"` (la note file sur la table, seulement `lieu:restaurant`), `effet="surgit"` (le homard sort du saladier).
- Immeuble (31/12) : `lieu:immeuble` (coupé en deux, la nuit : Mamie au RDC, Tonton au 1er, la tante au 2e, le maire au 3e, tous avec un balai ; params
  `focus` + `serre`, `visages`, `gestes`, `tape` [qui tape], `chaine: True` = ils tapent l'un après l'autre et la caméra monte, `chez: {"ou": "maire", "qui": [...]}` =
  tout le monde chez lui, `vide` [appartements éteints], `rideau` (qui a tiré le rideau), `descend: True`, `sans` (étage supprimé), `sans_balai`), `lieu:toit` (`la` [3 ou 5
  habitants]), `objet:mot` (`lignes` ≤ 3 × 22, `reponses` ≤ 17 petits papiers), `objet:lustre`, `objet:balai` (sous vitrine, `texte` ≤ 14),
  `objet:porte` avec `rai: True`, `verrou: False`, `nuit: True`, `decor="chambre"` (nuit, pyjama, balai ; `chez` = le papier peint), `decor="toit"`, `decor="hall"`,
  `effet="toc"` (trois coups au plafond, son et balai calés ; `quand` = moment dans le plan).
- `question` : une question au public, posée par la dernière réplique (« Et toi, tu … ? »).
- Humour : précis (chiffres, objets, heures), mot drôle en dernier ; vise le politicien dans son rôle public.
- Pas d'animaux. Pas de prénom de héros.
- Durif : pas de nouvel épisode tant que le propriétaire n'a pas tranché (26/12 : ses propos récents font polémique).
- Interdit : handicap, trouble de la parole, santé, physique, âge, origine, religion, sexualité, sexuel sur une
  personne réelle, vie privée, justice et affaires, fausse citation présentée comme réelle, appel à voter, violence
  réelle, moquerie des électeurs ou d'un groupe. Durif : son personnage public seulement.
- Test avant `--write` : pour chaque réplique, qu'est-ce qu'on VOIT ? Un ado sans le son comprend-il l'histoire ?
