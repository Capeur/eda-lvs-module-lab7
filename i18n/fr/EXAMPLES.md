# Exemples — correspondance des dispositifs (learn_lvs Lab 07)

## Objectif

> **Pont (depuis le Lab 06) :** au Lab 06, vous avez lié chaque dispositif du layout à un nom du schéma — mais une
> liaison n'est qu'une affirmation. Le Lab 07 la vérifie : chaque paire liée s'accorde-t-elle sur le type de dispositif ?

Étant donnés les dispositifs du schéma, les dispositifs du layout et la table de liaison (construite au Lab 06), décider pour
chaque **paire liée** si les deux dispositifs s'accordent sur le **type**, et produire la partition `matched[]` /
`mismatches[]` avec ses compteurs. Une liaison n'est qu'une affirmation — ce module la vérifie.

Périmètre (carte du curriculum) : la construction du graphe et la table de liaison elle-même appartiennent aux labs précédents ; toute
comparaison de connectivité après la correspondance appartient à un lab ultérieur et est hors périmètre ici.

## API

```python
validate_binding(data)  # -> None, ou lève ValueError avec le message R5 exact
match_devices(data)     # -> {"matched": [entry, ...], "mismatches": [entry, ...],
                         #     "count": int, "mismatch_count": int}
```

- `data` est le dict d'instance chargé depuis un fichier `examples/*.json` (même convention d'appel que
  `courses/learn_lvs/common/solvers.py`, pour que vous puissiez comparer).
- `entry = {"layout": str, "schematic": str, "type": str, "ok": bool}` — exactement ces quatre clés.
  `"type"` est le type du dispositif **layout**, même quand les deux types sont en désaccord.
- `"mismatchCount"` est aussi accepté ; le format fil (`--json`) l'écrit toujours en camelCase.
- Lève `ValueError` avec le message R5 exact sur les références pendantes ou une table de liaison manquante.

## Les règles (écrites exactement)

| # | Règle |
|---|---|
| R1 | Les paires liées sont traitées dans l'**ordre des ids layout triés par point de code** (Python `sorted()`) : jamais l'ordre du fichier, jamais une collation locale/numérique, jamais un tri de paires transformées en chaînes. `["X0","x1","A","a"]` → `["A","X0","a","x1"]` ; `["X1","X10","X2"]` → `["X1","X10","X2"]` ; `["X1","X1+"]` → `["X1","X1+"]` (un préfixe se trie en premier) ; les ids astraux se trient par vrai point de code, pas par unités de code UTF-16. |
| R2 | `ok = (layout.type == schematic.type)` ; l'entrée enregistre le type **layout**. Une liaison par le nom seul n'est **pas** une correspondance. |
| R3 | Les entrées `ok` vont dans `matched[]`, les autres dans `mismatches[]`, chacune dans l'ordre de traitement ; `count = len(matched)`, `mismatchCount = len(mismatches)`. |
| R4 | Les dispositifs **sans entrée de liaison sont ignorés** — ni correspondants, ni désaccords, ni comptés. |
| R5 | **Validation en amont** : la première référence pendante (ordre des points de code, id layout vérifié en premier) lève `ValueError("binding references unknown layout device '<id>'")` / `("... unknown schematic device '<id>'")` ; une table de liaison manquante lève `ValueError("missing binding.devices table")` ; une table présente mais vide `{}` est valide et correspond à 0/0. Jamais un `KeyError`/`TypeError` brut. |
| R6 | Le document fil `--json` transporte **exactement** les clés de la scène match (`{schematic, layout, binding, match}` ; cartes `{id, type, pins}` ; `binding {devices}` seulement ; `match {matched, mismatches, count, mismatchCount}` ; entrées `{layout, schematic, type, ok}`). Chaque clé est toujours présente — les valeurs absentes sont des `null` explicites ou des conteneurs vides, jamais supprimées. Les cartes gardent l'ordre du fichier ; les clés de binding sont émises triées par point de code. Périmètre match uniquement. |
| R7 | **Déterministe** : aucun PRNG nulle part ; Python et le jumeau JS sont d'accord à 0-DELTA près (`--vs-node`). |

## Pseudo-code

```text
valider chaque entrée binding.devices en amont                    # R5
pour chaque id layout L dans les clés binding.devices triées par point de code :  # R1
    S   ← binding.devices[L]
    ok  ← (layout[L].type == schematic[S].type)                  # R2
    entry ← {layout: L, schematic: S, type: layout[L].type, ok: ok}
    ajouter entry à matched si ok sinon à mismatches             # R3
count ← len(matched);  mismatchCount ← len(mismatches)           # R3
les dispositifs sans entrée de liaison n'apparaissent jamais     # R4
```

## Tables de référence

Collées depuis `python3 examples/match_devices_check.py --show` (chaque nombre ci-dessous vient du
vérificateur ; régénérez avec `--dump-goldens` après un changement de règle délibéré).

### Instances de fichiers (`examples/*.json`)

| Instance | Ordre de traitement (R1) | Résultat de référence | Pourquoi c'est important |
|---|---|---|---|
| `tiny_lvs.json` | X0, X1 | matched : X0→mn1 (nmos, ok), X1→mp1 (pmos, ok) ; **count=2, mismatchCount=0** | L'onduleur canonique : les deux paires liées s'accordent sur le type. |
| `type_flip.json` | X0, X1 | matched : X0→mn1 (nmos, ok) ; mismatches : X1→mp1 (**type=nmos**, ok=false) ; **count=1, mismatchCount=1** | La vérification du type fait basculer une paire liée — une correspondance par le nom seul laisserait passer X1→mp1 à tort. L'entrée enregistre le type **layout** (nmos), pas le pmos de mp1. |
| `sort_order.json` | ordre du fichier x1, X2, X10, A0 → **A0, X10, X2, x1** | matched : A0→mp1, X2→mn2, x1→mp2 ; mismatches : X10→mn1 (pmos vs nmos) ; **count=3, mismatchCount=1** | L'ordre des points de code, pas l'ordre du fichier : `A0` < `X10` < `X2` < `x1` (`A`<`X`<`x` ; `X10`<`X2` parce que `1`<`2`). |
| `unbound_device.json` | X0, X1 | identique à tiny_lvs : **count=2, mismatchCount=0** | Le layout X2 et le schéma mn2 n'ont pas d'entrée de liaison — ils n'apparaissent nulle part (R4). |
| `empty_binding.json` | (aucun) | matched=[], mismatches=[], **count=0, mismatchCount=0** | Une table présente mais vide est valide : zéro paire liée correspond à 0/0. |
| `dangling_layout.json` | X0, X9 | **ValueError propre : `binding references unknown layout device 'X9'`** | La validation en amont nomme l'id pendant ; aucun verdict n'est produit du tout (R5). |
| `dangling_schematic.json` | X0 | **ValueError propre : `binding references unknown schematic device 'mn9'`** | Le côté schéma d'une paire est aussi validé (R5). |

### Sondes du comparateur (sondes de code dans le vérificateur — tests de régression pour R1/R5/R6)

| Sonde | Référence | Pourquoi c'est important |
|---|---|---|
| `mixed_case_sort` | ordre **A, X0, a, x1** ; count=4 | L'ordre des points de code place les majuscules avant les minuscules — une collation locale donne un autre ordre (Gate 0 D1). |
| `prefix_keys` | ordre **X1, X10, X2** ; count=3 | Un préfixe se trie avant son extension ; ensuite `1` < `2`. |
| `prefix_pair_sort` | ordre **X1, X1+** ; count=2 | Tri de clés, pas tri de paires transformées en chaînes : trier `"X1+,mp1"` vs `"X1,mn1"` comme des chaînes les inverserait (`+` < `,`). |
| `astral_codepoint` | ordre **X\uE000, X\U0001F600** ; count=2 | Les vrais points de code (0xE000 < 0x1F600) ; l'ordre par unités de code UTF-16 les inverserait. |
| `type_mismatch` | mismatches : X0→mn1 (**type=pmos**, ok=false) ; **count=1, mismatchCount=1** | En cas de désaccord, l'entrée enregistre quand même le type **layout** (R2). |
| `null_pin_wire` | match inchangé (count=2, mismatchCount=0) ; le fil garde `"G": null` | Les valeurs absentes restent des **null explicites** sur le fil — jamais une clé supprimée (R6, politique Gate 0 D2/D3). |
| `missing_binding` | **ValueError propre : `missing binding.devices table`** | Aucune section `binding` du tout — une erreur propre, pas un plantage brut (R5). |
| `missing_devices_key` | **ValueError propre : `missing binding.devices table`** | `binding` présent mais sans `devices` — même erreur propre (R5). |

## Essayez ceci

```bash
python3 examples/match_devices_check.py                  # chaque instance + sonde, impl de référence
python3 examples/match_devices_check.py --show           # les règles + chaque table de référence
python3 examples/match_devices_check.py --instance examples/type_flip.json
python3 examples/match_devices_check.py --impl my_match.py                        # vérifie VOS fonctions
python3 examples/match_devices_check.py --impl examples/ok_impl.py                 # impl correcte : tout PASS
python3 examples/match_devices_check.py --impl examples/wrong/wrong_name_only.py    # doit ÉCHOUER
python3 examples/match_devices_check.py --vs-node        # jumeau JS vs Python : 0-DELTA, en direct
python3 examples/match_devices_check.py --json           # le fichier de données de la scène match (storyboard.md)
python3 examples/match_devices_check.py --json --instance examples/dangling_layout.json
#   -> stderr: match: binding references unknown layout device 'X9'   (exit 1)
python3 examples/match_devices_check.py --json-dir /tmp/lvs-bundle   # fichiers de scène + traces.json + seeds.json
```

### Implémentations délibérément fausses (`examples/wrong/`) — chacune doit ÉCHOUER

| Fichier | Règle cassée | Résultat mesuré |
|---|---|---|
| `wrong_name_only.py` | R2 — ne compare jamais les types (une liaison seule n'est pas une correspondance) | exit 1, 13 FAIL |
| `wrong_file_order.py` | R1 — itère la liaison dans l'ordre du fichier | exit 1, 9 FAIL |
| `wrong_locale_sort.py` | R1 / Gate 0 D1 — tri insensible à la casse (style locale) | exit 1, 6 FAIL |
| `wrong_dangling_crash.py` | R5 / Gate 0 D4 — pas de validation en amont, `KeyError` brut | exit 1, 4 FAIL |
| `wrong_dropped_keys.py` | R6 / Gate 0 D2-D3 — supprime des clés quand elles sont vides | exit 1, 20 FAIL |
| `wrong_unbound_counted.py` | R4 — compte les dispositifs non liés dans `mismatch_count` | exit 1, 6 FAIL |
| `wrong_schematic_type.py` | R2 — le `type` de l'entrée enregistre le côté schéma | exit 1, 7 FAIL |
| `ok_impl.py` (correct) | aucune | exit 0, **130 PASS, 0 FAIL, 0 SKIP** |

## Questions de départ (demandez *pourquoi*)

1. Dans `sort_order.json`, pourquoi X10 est-il traité avant X2, et pourquoi A0 est-il traité en tout premier ?
2. Dans `type_flip.json`, la liaison dit X1→mp1. Pourquoi la paire est-elle quand même un désaccord — et de qui
   l'entrée enregistre-t-elle le type ?
3. Pourquoi `unbound_device.json` donne-t-il exactement les mêmes compteurs que `tiny_lvs.json` ?
4. Quelle est la différence entre `empty_binding.json` (0/0) et une table de liaison manquante (erreur
   propre), et pourquoi la ligne est-elle tracée là ?
5. Pourquoi une référence pendante doit-elle être rejetée **avant** qu'aucun verdict ne soit produit, au lieu de
   simplement sauter cette paire ?

> **Passation (vers le Lab 08) :** l'accord sur le type est nécessaire mais pas suffisant : deux dispositifs peuvent correspondre par
> le type alors que leurs broches atterrissent sur les mauvais réseaux. Le Lab 08 compare la connectivité des broches après renommage.
