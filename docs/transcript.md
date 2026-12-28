# Device matching

**Module id:** module03-01-device-match
**Lab:** device-match
**Tracks:** A (implement) · B (browser lab)

## Slide 1 — Device match

Two devices can share a bound name and still be different kinds. In Lab six you bound every layout device to a schematic name. But a binding is only a claim. This lab checks that claim, pair by pair. Let us see how the check works. By the end, you will run it yourself.

## Slide 2 — Why check at all

The schematic is what we designed. The layout is what gets built. If the two disagree, the chip we receive is not the chip we meant. A mismatch found late is expensive. Matching catches that early.

## Slide 3 — Our tiny inverter

We keep the same tiny inverter as before. The schematic has two devices: mn1 and mp1. mn1 is an nmos device. mp1 is a pmos device. The layout has two devices too: X0 and X1. X0 is an nmos device. X1 is a pmos device.

## Slide 4 — The binding table

Lab six already bound X0 to mn1, and X1 to mp1. We take that table as given. This lab never rebuilds it. Our only question is whether each bound pair really agrees.

## Slide 5 — A name is not a match

A binding only claims that two devices are the same device. It does not prove it. Anyone can write a name in a table. A table entry costs nothing. A name is cheap to write. A type is a fact about the silicon. To check the claim, we look at something real about both devices.

## Slide 6 — The type

We look at the device type. There are two types here: nmos and pmos. A pair matches only when both sides agree on type. So nmos pairs with nmos, and pmos with pmos.

## Slide 7 — Pause and guess

Pause and guess: the binding says X1 is mp1. Is that name enough to call the pair a match?

## Slide 8 — No, not enough

No: a name alone is not a match. The tool asks a second question about every bound pair. The first question was the name. The second question is the type. Does the layout device have the same type as its schematic partner? Only a yes becomes a match.

## Slide 9 — Why type matters

Why care about type? An nmos device and a pmos device conduct differently. Swapping one for the other changes how the circuit behaves. Two devices with different types are not interchangeable. A wrong type is a real bug, not a naming quibble. The type check is what catches it.

## Slide 10 — The verdict

Each bound pair gets a verdict entry. The entry has four fields. They are layout, schematic, type, and ok. The field ok says whether the two types agree.

## Slide 11 — Whose type

The type field records the layout device's type. It does so even when the two sides disagree. So an entry always shows what the layout really is.

## Slide 12 — Two lists

An ok verdict goes to the matched list. Any other verdict goes to the mismatches list. Two counters summarize the run. One counts the matched pairs. The other counts the mismatches.

## Slide 13 — First pair

First pair: X0 and mn1. X0 is an nmos device. mn1 is an nmos device. The types agree, so ok is true. The pair goes to the matched list.

## Slide 14 — Second pair

Second pair: X1 and mp1. X1 is a pmos device. mp1 is a pmos device. Again the types agree. This pair also goes to the matched list.

## Slide 15 — The counters

Both pairs matched. The count is two. The mismatch count is zero. For this inverter, every bound pair is a true match.

## Slide 16 — Pause and guess

Pause and guess: what if the type of X1 were flipped to nmos? Would the pair X1 and mp1 still match?

## Slide 17 — Mismatch

Mismatch: the two types differ. The layout side is nmos. The schematic side is pmos. The layout built the wrong kind of device. So the pair lands in the mismatches list. One pair matched. One pair did not. The count is one. The mismatch count is one.

## Slide 18 — The entry tells the truth

Look at the entry for that pair. Its type field says nmos. That is the layout device's type, exactly as the rule promises. The schematic side's type appears nowhere in the entry.

## Slide 19 — Only the type changed

The binding did not change. Only the type of X1 did. One flipped type was enough to fail the pair. A name-only check would have waved this pair through. The mismatches list keeps the pair, with its entry, for you to inspect.

## Slide 20 — Pause and guess

Pause and guess: four bound pairs wait in a file. The file lists x1, X2, X10, and A0, in that order. Which pair does the tool check first?

## Slide 21 — A0 goes first

A0 goes first. The tool does not use the file order. It sorts the layout names as plain text, character by character. Capital A comes before capital X. And capital letters come before lowercase ones. This order is called code-point order. The same order holds on every run, on every machine.

## Slide 22 — Characters, not values

Sorting compares characters, not numeric values. So X10 comes before X2, because the character one sorts before two. The full order is A0, X10, X2, and x1.

## Slide 23 — Four verdicts

Watch all four verdicts in that order. A0 with mp1: both pmos, a match. X10 with mn1: pmos against nmos, a mismatch. X2 with mn2: both nmos, a match. x1 with mp2: both pmos, a match. The count is three. The mismatch count is one.

## Slide 24 — No luck involved

The order is fixed, so every run gives the same verdicts in the same sequence. There is no randomness anywhere in this check.

## Slide 25 — Pause and guess

Pause and guess: a binding names only some of the devices. What happens to a device that has no entry?

## Slide 26 — Ignored

Nothing: a device with no entry is simply ignored. It is not matched, and not a mismatch. An extra layout device and an extra schematic device can sit unbound. They appear nowhere in the result.

## Slide 27 — The counters do not move

The count stays two. The mismatch count stays zero. Exactly as if the extra devices were not there.

## Slide 28 — A dangling reference

Now a worse case. The binding names a device that does not exist. It says X9 is bound to mp1, but the layout has no device X9. The tool stops before any verdict is produced. The error is clean, and it names the culprit. It says the binding references unknown layout device X9. No partial result appears. A clear error beats a raw crash.

## Slide 29 — An empty table

What if the binding table is empty? Zero bound pairs give zero verdicts. The count is zero, and the mismatch count is zero. No pairs, no verdicts, no crash. An empty table is valid, not an error.

## Slide 30 — Remember

Let us remember the key ideas. A match needs the binding and an equal type. Unbound devices are ignored. A dangling reference stops the run with a clean error. And the processing order is fixed: code-point order.

## Slide 31 — Your turn

In the browser lab, run the match on our inverter. You should see two matched pairs and zero mismatches. In the Python track, the checker gives the same numbers. Then try flipping one type, and watch a mismatch appear. Finally, try a binding that points nowhere. Each try teaches one rule.

## Slide 32 — What matching does not see

Our verdict looks at types only. It never looks at the pins of a device. Two devices can match on type while their pins land on the wrong nets.

## Slide 33 — Next

That limit is exactly what the next lab solves. Lab eight checks pin connectivity after renaming. Pause and guess: what does our verdict never check?
