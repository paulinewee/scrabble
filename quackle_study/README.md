# Inkling Mini strategy study

The fixed dataset contains one diagnostic position (case 0) and 12 test positions. Each test position has three independent tasks. The experiment tests information provided to the player. All conditions use identical placement rules and menus.

The design was fixed before the managed calls. Primary endpoint: the selected play's mean immediate-plus-best-next-turn score over 24 common evaluation refills. The two planned paired contrasts are static minus rack and lookahead minus static. Restrict comparisons to boards with three valid responses, report missingness, and exclude the diagnostic. Also compare the raw choice to the highest immediate, static and preview rankings. These are descriptive matched estimates, without a population-level significance claim.

## Reproduce

From the repository root, fetch the pinned [Quackle v1.0.1 TWL06 superleaves](https://raw.githubusercontent.com/quackle/quackle/d2a13fb/data/strategy/twl06/superleaves). The preparer checks its SHA-256. It emits board setups and common random rack draws. The scorer uses the site's full-length ENABLE word search for the next solo turn.

```sh
set -o pipefail
.venv/bin/python solo_scrabble/quackle_study/prepare.py /path/to/superleaves | node solo_scrabble/quackle_study/score.cjs > solo_scrabble/quackle_study/cases.json
.venv/bin/python solo_scrabble/quackle_study/run.py
.venv/bin/python solo_scrabble/quackle_study/report.py
```

The hosted harness sends a fresh single-completion request without tools on every task. Only the choice-specific public prompt is sent. All candidate grades and the 24 private draw outcomes stay outside the model conversation. No paid fallback or substitute policy supplies missing picks. The runner uses idempotency keys, validates the diagnostic score before the batch, and checks completed scores against both the hosted rewards and the local fixture.
