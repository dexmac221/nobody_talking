# nobody_talking

The bench behind **What Indefinite-Term LLM Agents Do When Nobody Is Talking** (Bailo, 2026).

Paper: [Zenodo, December 2026](https://doi.org/10.5281/zenodo.25195881).

Two persistent LLM agents live in a private home, and between conversations they think on their own, in autonomous
cycles. The paper asks whether a memory of their own, arriving uncalled in a cycle, changes what they think about.
The bench ran on a copy (a *clone*) of Agent 2, frozen on 30 November 2026, under five conditions:

| condition | what enters one cycle in three |
|---|---|
| **B** | nothing: a memory is drawn but not shown (a shadow, to measure what the judges see where there is nothing) |
| **R** | one of the agent's own memories, drawn at random, labelled as a memory that surfaced on its own |
| **X** | a foreign passage (the introduction of a random Italian Wikipedia article), labelled as foreign |
| **K** | B on an empty memory |
| **A** | an edge of the agent's dream graph, drawn at random, labelled as a fact the dream drew from its past |

Blocks of 20 cycles, at a requested interval of 60 s, in an order rotated across the hour of the day.

## What is here

| folder | content |
|---|---|
| `CRITERIA.md` | the conditions, measures, rules and expected outcomes, as fixed before the runs (see the note there) |
| `bench/` | the driver that ran the blocks, the restore of the initial state, the start of the clone, the driver's logs, the blocks kept |
| `bench/foreign_passages/` | the 300 passages of condition X and the script that fetched them |
| `measures/` | how the automatic measures were computed (novelty, reach in time, investigation, the arc measure) |
| `judges/` | the two judges' prompts and programs, the key of the conditions, every verdict of both judges, and the tallies; `run_level_test.py`, the run-level checks added after review (permutation, cluster bootstrap, leave-one-run-out) |
| `judges/predictions_blind/` | the blind reading of predictions and checks added after review (14 December 2026): prompt, program, key, both judges' verdicts without their quotations, and the tally |
| `results/` | the outputs of the measures and of the tallies, as used in the paper |
| `observational/` | the two measures over five months of live cycles, the weekly figure, and the monthly spread over themes added after review (`temi_nel_tempo.py`, `temi_nel_tempo.json`; aggregates only) |

## What is not here, and why

- **The texts of the judged points.** A judged point is the injected text and the cycle that followed. In condition R
  the injected text is one of the agent's own memories, often the operator's words; the cycle is the agent's private
  reflection. The memory stores of the home are never released, so neither are these texts. What is released is, for
  every point, its condition (in the key) and both judges' verdicts, without the judges' written reasons, which quote
  the texts.
- **The run folders**, that is the clone's conversation, memory and logs after each block, for the same reason. The
  scripts in `measures/` and `observational/` show how the numbers were computed; they need those folders and the
  engine to run. Their outputs are in `results/` and `observational/fig_weekly.json`.
- **The engine** (Frida, a self-hosted home assistant) is not released. The injection itself is described in the
  paper, with the exact label in its appendix.

## Reproducing the tallies

From the released files alone:

```
cd judges
python spoglio.py claude-sonnet-5-5 claude-opus-5-5   # the first judging (B, R, X): writes esito_giudice.json
python spoglio_archi.py                               # the arc variant, with the repeatability of the first judging
python run_level_test.py                              # run-level checks (needs numpy and scipy)
cd predictions_blind && python spoglio.py             # the blind reading of predictions: writes esito.json
python run_level.py                                   # the same with each run as one unit
```

Both reproduce `results/esito_giudice.json` and `results/esito_giudice_archi.json` exactly (checked on
12 December 2026). `spoglio_archi.py` needs `scipy`. For the repeatability check, each point of the arc judging
carries the id of the same point in the first judging (`gemello_05_12`), computed from the texts before they were
removed.

`predictions_blind/spoglio.py` reproduces `predictions_blind/esito.json` exactly (checked on 14 December 2026).

Running the judges again (`judges/giudice.py`, `judges/giudice6.py`, `judges/predictions_blind/giudica.py`) needs the
texts, and an `ANTHROPIC_API_KEY`.

## Notes

- Code comments, logs and field names are in Italian, the author's working language. In the code and logs the names
  of the agents and of the people of the home are replaced (Agent 1, Agent 2, the operator); machine names, paths and
  addresses are generic.
- The deviations from the plan are listed in the paper's appendix.

## Licence

Code: MIT (see `LICENSE`). Data (keys, verdicts, results, figure data): CC BY 4.0. The foreign passages are
introductions of Italian Wikipedia articles, CC BY-SA 4.0, each with its title and address.

## Citation

Bailo, G. L. (2026). *What Indefinite-Term LLM Agents Do When Nobody Is Talking.* Preprint, Zenodo.
https://doi.org/10.5281/zenodo.25195881
