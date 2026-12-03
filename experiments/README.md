# Running the experiments

Run these modules from the repo root after installing `requirements.txt`. Hosted runs use the Trajectory project configured in [pilot.py](pilot.py). You can browse existing games with the [local viewer](../README.md#run-it-locally).

## How the games differ

- **Free-form pilot.** [The pilot](pilot.py) asks a model to play three eight-turn games. It proposes a word and a position. After an illegal move the referee explains what went wrong and offers a few legal words. To check a saved pilot against the referee, run `python3 -m replays.review EVALUATION_ID`.
- **Open-ended games.** [The tournament](tournament.py) gives six models the same five full bags. Each model supplies its own word. If it leaves out the position, the referee finds the highest-scoring legal place for that word. [The retry launcher](retry_unfinished.py) repeats interrupted games with larger token limits.
- **Multiple choice.** The referee lists legal moves with their scores and the letters each would leave. [The repeat tournament](repeat_tournament.py) uses ten fresh tile orders. [The local controls](repeat_controls.py) play those same bags using immediate score or the value of the letters left on the rack.
- **Permissive Play.** [The launcher](permissive_play.py) accepts a word, a menu number, or a ranked list. The player can also ask the referee to finish the game. Each turn records who picked the move.

## Useful commands

```sh
python3 -m experiments.pilot --help
python3 -m replays.glossary --help
python3 -m replays.board_replay results/TRAJECTORY_ID/moves.json
```

The referee checks words against the public-domain ENABLE list by M. Cooper and Alan Beale. It uses words of two to fifteen letters. [Dictionary source](https://github.com/dolph/dictionary/blob/233d25a/enable1.txt) · [Authors’ notes](https://github.com/BartMassey/wordlists/blob/main/README-enable2k.txt)
