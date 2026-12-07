---
name: story-loop
description: Passe « boucles » sur un script de Reel — repérer chaque phrase qui ferme une question sans en ouvrir une nouvelle et la réécrire, puis écrire 3 ouvertures à tester en trial reels. À utiliser avant de valider un épisode (tools/ecrire_v6) ou pour diagnostiquer un script où l'on décroche.
---

# Story loop (écart de curiosité)

On ne swipe pas parce que c'est ennuyeux : on swipe quand il ne reste plus rien à se demander. La curiosité active
le circuit de la récompense (Kang et al., Caltech, *Psychological Science*, 2009) et Instagram dit prédire si l'on
regardera un reel jusqu'au bout (« Instagram Ranking Explained », 31 mai 2023). Donc : toujours une question ouverte.

## Passe 1 — chaque phrase

Pour chaque phrase du script, noter :
- **O** (ouvre) : elle crée une question (« Pourquoi ? », « Puis le maire annonce le pire », un compteur qui monte,
  « Sauf moi. J'avais un plan. », une conséquence annoncée, un chiffre qui promet la suite) ;
- **R** (relaie) : elle répond à la question d'avant ET en ouvre une autre (« Depuis, c'est la loi : un sourire,
  trois cents euros. » → combien de temps ça va tenir ?) ;
- **F** (ferme) : elle répond sans rien rouvrir. C'est là qu'on swipe.

Réécrire chaque **F** (sauf la toute dernière chute) avec une de ces relances, dans le ton de la phrase :
1. la conséquence pire qui arrive (« … et ce n'est que lundi ») ;
2. le chiffre qui grimpe (« Amendes : quatorze. À midi. ») ;
3. la réaction de quelqu'un qu'on va voir (« Le maire, lui, a une idée. ») ;
4. l'objet planté maintenant qui servira à la fin (le carnet d'amendes, le panneau) ;
5. la question que le spectateur se pose, dite à sa place, en trois mots max.

Jamais deux **F** de suite. Une liste de gags compte comme **F** si le 3e élément ne part pas en vrille.

## Passe 2 — trois ouvertures

Écrire 3 premières secondes différentes (champ `ouvertures` du lot, ≤ 7 mots chacune, texte à l'écran du tout
début) : une **question** (« Comment on en est arrivé là ? »), un **chiffre/enjeu** (« 4 millions d'amende. Pour un
bisou. »), une **contradiction** (« Ici, sourire coûte 300 €. »). La 1re sert à la version publique ; les deux autres
partent en trial reels (montrés seulement aux non-abonnés). On compare vues, partages, enregistrements à 48 h et on
garde le style gagnant (state/tests_ouvertures.json côté diffusion).
