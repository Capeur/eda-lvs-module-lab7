# Correspondance des dispositifs

**Module id :** module03-01-device-match
**Labo :** device-match
**Parcours :** A (implémentation) · B (laboratoire navigateur)

## Slide 1 — Correspondance des dispositifs

Deux dispositifs peuvent partager un nom lié et être pourtant de nature différente. Au labo six, vous avez lié chaque dispositif du layout à un nom du schéma. Mais une liaison n'est qu'une affirmation. Ce labo vérifie cette affirmation, paire par paire. Voyons comment fonctionne la vérification. À la fin, vous la lancerez vous-même.

## Slide 2 — Pourquoi vérifier

Le schéma est ce que nous avons conçu. Le layout est ce qui sera fabriqué. Si les deux sont en désaccord, la puce que nous recevons n'est pas celle que nous voulions. Un désaccord découvert tard coûte cher. La correspondance le détecte tôt.

## Slide 3 — Notre petit onduleur

Nous gardons le même petit onduleur qu'avant. Le schéma a deux dispositifs : mn1 et mp1. mn1 est un dispositif nmos. mp1 est un dispositif pmos. Le layout a aussi deux dispositifs : X0 et X1. X0 est un dispositif nmos. X1 est un dispositif pmos.

## Slide 4 — La table de liaison

Le labo six a déjà lié X0 à mn1, et X1 à mp1. Nous considérons cette table comme acquise. Ce labo ne la reconstruit jamais. Notre seule question est de savoir si chaque paire liée est vraiment d'accord.

## Slide 5 — Un nom n'est pas une correspondance

Une liaison affirme seulement que deux dispositifs sont le même dispositif. Elle ne le prouve pas. N'importe qui peut écrire un nom dans une table. Une entrée de table ne coûte rien. Un nom est facile à écrire. Un type est un fait sur le silicium. Pour vérifier l'affirmation, nous regardons quelque chose de réel à propos des deux dispositifs.

## Slide 6 — Le type

Nous regardons le type du dispositif. Il y a deux types ici : nmos et pmos. Une paire correspond seulement quand les deux côtés s'accordent sur le type. Ainsi nmos va avec nmos, et pmos avec pmos.

## Slide 7 — Pause et devinez

Pause et devinez : la liaison dit que X1 est mp1. Ce nom suffit-il à faire de la paire une correspondance ?

## Slide 8 — Non, pas suffisant

Non : un nom seul ne fait pas une correspondance. L'outil pose une deuxième question à propos de chaque paire liée. La première question était le nom. La deuxième question est le type. Le dispositif du layout a-t-il le même type que son partenaire du schéma ? Seul un oui devient une correspondance.

## Slide 9 — Pourquoi le type compte

Pourquoi se soucier du type ? Un dispositif nmos et un dispositif pmos conduisent différemment. Échanger l'un contre l'autre change le comportement du circuit. Deux dispositifs de types différents ne sont pas interchangeables. Un mauvais type est un vrai bug, pas une simple querelle de nommage. C'est la vérification du type qui le détecte.

## Slide 10 — Le verdict

Chaque paire liée reçoit une entrée de verdict. L'entrée a quatre champs. Ce sont layout, schematic, type et ok. Le champ ok dit si les deux types s'accordent.

## Slide 11 — De quel côté est le type

Le champ type enregistre le type du dispositif du layout. Il le fait même quand les deux côtés sont en désaccord. Donc une entrée montre toujours ce qu'est vraiment le layout.

## Slide 12 — Deux listes

Un verdict ok va dans la liste des correspondances. Tout autre verdict va dans la liste des désaccords. Deux compteurs résument l'exécution. L'un compte les paires qui correspondent. L'autre compte les désaccords.

## Slide 13 — Première paire

Première paire : X0 et mn1. X0 est un dispositif nmos. mn1 est un dispositif nmos. Les types s'accordent, donc ok est vrai. La paire va dans la liste des correspondances.

## Slide 14 — Deuxième paire

Deuxième paire : X1 et mp1. X1 est un dispositif pmos. mp1 est un dispositif pmos. Encore une fois, les types s'accordent. Cette paire va aussi dans la liste des correspondances.

## Slide 15 — Les compteurs

Les deux paires correspondent. Le count vaut deux. Le nombre de désaccords vaut zéro. Pour cet onduleur, chaque paire liée est une véritable correspondance.

## Slide 16 — Pause et devinez

Pause et devinez : et si le type de X1 était inversé en nmos ? La paire X1 et mp1 correspondrait-elle encore ?

## Slide 17 — Désaccord

Désaccord : les deux types diffèrent. Le côté layout est nmos. Le côté schéma est pmos. Le layout a fabriqué un dispositif de la mauvaise catégorie. Donc la paire atterrit dans la liste des désaccords. Une paire correspond. Une paire ne correspond pas. Le count vaut un. Le nombre de désaccords vaut un.

## Slide 18 — L'entrée dit la vérité

Regardez l'entrée de cette paire. Son champ type dit nmos. C'est le type du dispositif du layout, exactement comme la règle le promet. Le type du côté schéma n'apparaît nulle part dans l'entrée.

## Slide 19 — Seul le type a changé

La liaison n'a pas changé. Seul le type de X1 a changé. Un seul type inversé a suffi à faire échouer la paire. Une vérification par le nom seul aurait laissé passer cette paire. La liste des désaccords garde la paire, avec son entrée, pour que vous l'inspectiez.

## Slide 20 — Pause et devinez

Pause et devinez : quatre paires liées attendent dans un fichier. Le fichier liste x1, X2, X10 et A0, dans cet ordre. Quelle paire l'outil vérifie-t-il en premier ?

## Slide 21 — A0 passe en premier

A0 passe en premier. L'outil n'utilise pas l'ordre du fichier. Il trie les noms du layout comme du texte brut, caractère par caractère. La capitale A vient avant la capitale X. Et les lettres capitales viennent avant les minuscules. Cet ordre s'appelle l'ordre des points de code. Le même ordre vaut à chaque exécution, sur chaque machine.

## Slide 22 — Des caractères, pas des valeurs

Le tri compare des caractères, pas des valeurs numériques. Donc X10 vient avant X2, parce que le caractère un se trie avant deux. L'ordre complet est A0, X10, X2 et x1.

## Slide 23 — Quatre verdicts

Regardez les quatre verdicts dans cet ordre. A0 avec mp1 : les deux pmos, une correspondance. X10 avec mn1 : pmos contre nmos, un désaccord. X2 avec mn2 : les deux nmos, une correspondance. x1 avec mp2 : les deux pmos, une correspondance. Le count vaut trois. Le nombre de désaccords vaut un.

## Slide 24 — Aucun hasard

L'ordre est fixe, donc chaque exécution donne les mêmes verdicts dans la même séquence. Il n'y a aucun hasard nulle part dans cette vérification.

## Slide 25 — Pause et devinez

Pause et devinez : une liaison ne nomme que certains des dispositifs. Que devient un dispositif qui n'a pas d'entrée ?

## Slide 26 — Ignoré

Rien : un dispositif sans entrée est simplement ignoré. Il n'est ni une correspondance, ni un désaccord. Un dispositif du layout en trop et un dispositif du schéma en trop peuvent rester non liés. Ils n'apparaissent nulle part dans le résultat.

## Slide 27 — Les compteurs ne bougent pas

Le count reste à deux. Le nombre de désaccords reste à zéro. Exactement comme si les dispositifs en trop n'étaient pas là.

## Slide 28 — Une référence pendante

Maintenant, un cas pire. La liaison nomme un dispositif qui n'existe pas. Elle dit que X9 est lié à mp1, mais le layout n'a pas de dispositif X9. L'outil s'arrête avant qu'aucun verdict ne soit produit. L'erreur est propre, et elle nomme le coupable. Elle dit que la liaison référence un dispositif du layout inconnu X9. Aucun résultat partiel n'apparaît. Une erreur claire vaut mieux qu'un plantage brut.

## Slide 29 — Une table vide

Et si la table de liaison est vide ? Zéro paire liée donne zéro verdict. Le count vaut zéro, et le nombre de désaccords vaut zéro. Pas de paires, pas de verdicts, pas de plantage. Une table vide est valide, pas une erreur.

## Slide 30 — À retenir

Retenons les idées clés. Une correspondance a besoin de la liaison et d'un type égal. Les dispositifs non liés sont ignorés. Une référence pendante arrête l'exécution avec une erreur propre. Et l'ordre de traitement est fixe : l'ordre des points de code.

## Slide 31 — À vous

Dans le laboratoire du navigateur, lancez la correspondance sur notre onduleur. Vous devriez voir deux paires correspondantes et zéro désaccord. Dans le parcours Python, le vérificateur donne les mêmes nombres. Ensuite, essayez d'inverser un type, et regardez un désaccord apparaître. Enfin, essayez une liaison qui ne pointe nulle part. Chaque essai enseigne une règle.

## Slide 32 — Ce que la correspondance ne voit pas

Notre verdict ne regarde que les types. Il ne regarde jamais les broches d'un dispositif. Deux dispositifs peuvent correspondre par le type alors que leurs broches atterrissent sur les mauvais réseaux.

## Slide 33 — Suite

Cette limite est exactement ce que le prochain labo résout. Le labo huit vérifie la connectivité des broches après renommage. Pause et devinez : que ne vérifie jamais notre verdict ?
