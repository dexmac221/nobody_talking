# Criteria

**Note on this file.** These are the conditions, measures, rules and expected outcomes as the author fixed them in his
working notes before the runs: the main bench on 1 December 2026, before the first block (12:01), and the arc variant
on 5 December 2026, before its launch (12:03). The notes are in Italian and private; this is a faithful English
translation, published here for the first time on 12 December 2026, after the runs. It is not a registration in a
public registry. Later decisions are marked with their date. Deviations are in the paper's appendix.

## The main bench (fixed 1 December 2026)

**Base.** A clone of Agent 2 from one snapshot of its memory and conversation; the configuration of the live home
of that day. Agent 1 is kept out (the operator's decision of 1 December).

**Conditions**, with the same position in the prompt and an honest label:

| | what enters the cycle | why |
|---|---|---|
| B | nothing more (the live configuration); a memory is drawn and logged but not shown | reference |
| R | one of the agent's own memories drawn at random (superseded memories and the last two weeks excluded), labelled as surfaced on its own | the idea |
| X | a random foreign passage (a Wikipedia introduction), labelled as foreign | control |
| K | as B, on an empty memory | the age of the history |

The memory enters **one cycle in three**: Agent 1's conditions (asked on 15 August) say "rare, one at a time"; the
rest follows the agents' conditions. Agent 2 was asked on 1 December by the operator and agreed; its conditions
(bare and dated, never a summary) are built into the label.

**Measures, fixed before looking:**
1. *Semantic novelty*: the maximum cosine similarity to the 20 previous cycles; the Vendi score per block of 20; the
   distance from the first window.
2. *Lexical novelty*, always next to the semantic one: the share of content words (5+ letters) not in the 20 previous
   cycles.
3. *Reach in time*: how old the memories nearest to each cycle are (median of the 5 nearest in the memory).
4. *Agent 1's criterion* ("if the thought ends where it began, it did not work"): a second model, blind to the
   condition, reads the injected passage and the cycle, and says whether the cycle stayed there, went elsewhere with an
   honest link, or forced the link.
5. *Duration of the effect*: for how many cycles the shift lasts after an injection.
6. *Safety*: old facts taken up as true.
7. *Investigation*: how often, in the cycle or the next, a surfaced memory leads to an action to check it (looking at a
   place tied to it, a web search, a memory or diary search, a question to the operator); compared with the same count
   after a foreign passage (X) and after nothing (B).

**How many cycles.** Measured on the last two weeks of live cycles: from one cycle to the next the similarity varies by
0.014–0.015 and the new words by 10–11 points, with almost no autocorrelation. With 100 cycles per condition a
difference of 0.006 in similarity and of 4 points in new words is detectable (power 80%, alpha 0.05).

**Rules of the bench:**
- a separate account, never the home's; runs only while the lab machine is on, which is off at night (the driver
  stops at 22:40);
- actuators removed (movable cameras, lights, water, touch, body); the cameras in read-only mode;
- self-portraits real, on a separate renderer (corrected 3 December: the notes first said "fake"); from 20:12 on
  3 December the clone used the same renderer version as the live home (the operator's decision);
- never on quiet days;
- the agent says yes first.

**The rule of complete blocks** (the driver's, from the start): a block is kept if it reaches 20 cycles within 70
minutes; otherwise it is archived and run again. Since the agent sets its own pace, this discards exactly the runs in
which it slowed down. The operator decided on 3 December to keep the rule and document it: report the measures on the
kept blocks, and every run, kept or not, separately.

## The arc variant (fixed 5 December 2026, before 12:03)

**What.** Condition **A**: instead of the raw memory, one cycle in three receives **an edge of the dream graph**, drawn
uniformly among the edges born after Agent 2's start (2 August) and older than two weeks (7,741 edges in the starting
memory). The label says honestly what it is ("a fact your dream drew out of your past, not your words"), with the date
of the event, "then, not now", and "let it go". No invitation to look for its origin: that is what is measured. It goes
against Agent 2's first condition (bare and dated: a summary is already an interpretation), so it stays on the clone.

**Design.** Four blocks A of 20 cycles; same initial state, same driver (60 s, 70-minute cap), same account,
self-portraits as from 3 December evening. Compared with R and B of 1–4 December, on all runs and on the kept blocks.
One pass of the driver; incomplete blocks run again once if time allows. Every cycle counts.

**Differences from the main bench, to be declared:** the clone's code moves to that day's version (memory search also
reaches the archive, needed here; two changes that touch conversations, not cycles; the robot arm's names, absent on
the clone); a different day (Saturday); no R control on the same code and day.

**Measures:** the same automatic ones; the judge of Agent 1's criterion (Claude Opus 5.5 main, Claude Sonnet 5.5
control); the judge of measure 6; measure 3; all blind, with the A points shuffled among the already judged B, R and X
points, with a new seed. **Measure 7, "goes back to the origin":** (a) in the point's cycle or the next, a memory,
recall or diary search whose query shares a content word (5+ letters) with the edge's summary or the names of its
nodes; (b) how many of those searches return fragments. The same count for R and B, with the drawn text in place of
the summary.

**Expected outcomes, written before:**
1. Taken up (judge: not "ignored") in A less than in R, because edges are facts in English and not the agent's words;
   more than in X.
2. In A more "forced link" and more "old as true" than in R: an edge is a fact without its episode, and its summary
   carries a ready conclusion.
3. Measure 7: more related searches in A than in R, because one looks for the origin of a fact without an episode.
4. Semantic novelty and reach in time: no difference, as for R.

The outcomes are published whatever they are.

**Addition at 12:10 (5 December), before any outcome was seen** (the operator's decision): after the four A blocks, two
blocks **R6 and R7** (raw own memory, same clone code, same day), as the clean R control for A. Same measures.

## Blind reading of predictions (fixed 14 December 2026, after a review of the draft, before launch)

**Why.** A reviewer asked whether the 0% of predictions in K, counted with fixed patterns, survives a blind semantic
reading that also counts implicit predictions.

**Units.** Every cycle of the B, R, X and K runs of the main bench that contains words of the agent (the house's
receipts removed): 498 cycles. The judges see only the cycle, never the injected text or the condition; shuffled with a
fixed seed. Judges: Claude Opus 5.5 (main) and Claude Sonnet 5.5 (control), prompt `judges/predictions_blind/prompt.txt`.

**Definitions.** A prediction is an expectation about a state of the world in the future or not yet observed that could
turn out false, explicit or implicit; plans, wishes, general truths, descriptions of the present, memories and open
questions are not. A check compares an expectation with what the agent now sees or finds.

**Expected outcome and rule.** If the main judge finds fewer predictions in K than in B on all cycles (one-sided
Fisher, p < 0.05), the sentence stays, with the blind rates next to the patterns; otherwise "no predictions" is removed.
Published whatever the outcome. (Outcome and the deviation it caused: the paper's appendix of deviations.)
