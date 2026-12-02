# Solo Scrabble 🟨

Would you spend your last S for 24 points, or take 20 and save it to turn CAT into CATS later? I use solo Scrabble to test whether language models can plan beyond their next move. Each model plays alone, draws seven letters at a time from a bag of 100, and tries to earn the highest final score.

I run the games on Trajectory and give each model the same tile orders. In some experiments, the models come up with their own words. In others, a Python referee offers legal moves and the models choose. The referee scores every play. A Greedy player gives us a score to beat by always taking the most points available that turn.

These games measure how the models play today. The next question is whether training on final scores can help them make better moves when they face a new bag of letters.

🎬 [Watch a game move by move](https://soloscrabble.vercel.app/#boards) · [Compare the models’ scores](https://soloscrabble.vercel.app/#experiment=permissive&view=results)

## Deploy the website

Run `python3 build_site.py` from the root of this repository and publish the resulting `dist/` directory with a static web host. The build requires Python 3.11 or later and uses the saved games in this repository. It runs without Trajectory credentials. The published site includes the boards, replays, exact messages, dictionary, and recorded usage. It also works under a repository subpath.

To preview the same build locally, run `python3 -m http.server 8000 --directory dist` and open [the preview](http://localhost:8000/). To use the local viewer with Trajectory syncing, install `requirements.txt` in your Python environment and run `python3 serve.py`.


Open the [local run explorer](http://localhost:8773/) to browse all cached runs, games, racks, legal alternatives and model replies. To restart it from the project root, run `.venv/bin/python -B serve.py`. **Sync runs** reads Scrabble evaluations under Test Agent from the saved pauline profile. Cached games work offline. The browser receives only run metadata and game records.

## Everyone plays multiple-choice Scrabble, again

The repeat gives the ten players from the original leaderboard ten new shared tile orders. The referee uses the same move generator and scoring. Each player gets a separate board. The greedy and leave value players also play all ten games. The repeat has its own scoreboard, partial and complete replays, and turn-by-turn comparisons. [See the repeat](https://soloscrabble.vercel.app/#experiment=repeat&view=results)

The ten shuffle seeds are recorded as `REPEAT_SEEDS` in `runtime/openplay.py`. The launchers are `repeat_tournament.py` for the chat models and `repeat_jev.py` for Jev’s decision interface. The two local comparison players use `repeat_controls.py` with the pinned Quackle leave table. Opening or building the website reads the saved results offline.

## Free-form pilot

One model plays three independent eight-turn games in order. Its reward is the sum of placement points across all 24 turns. It receives only the current board, rack, bag count, score and its earlier strategy notes. The server shuffles a fresh 100-tile English bag for each game. Seeds are private to the referee during play and published in the source for reproducibility.

The referee uses the classic 15×15 layout, English tile frequencies, two zero-point blanks, 50 points for using all seven rack tiles, and scoring for every crossing word. Newly covered premium squares apply on that turn only. Players can pass or exchange owned tiles when at least seven tiles remain in the bag. The solo time limit ends each game after turn eight with no rack deduction.

The model proposes its own full word, starting coordinate and direction. After an illegal reply, it gets a reason and up to four verified short-word choices. It may still invent a different move. A second invalid reply spends the turn as a logged pass. Every accepted move, draw (recoverable from rack changes), attempt and board is preserved. Two short strategy reflections carry across games. Success on these fixed seeds measures performance on this pilot; testing improvement requires new bags and a matched comparison.

The dictionary is the public-domain ENABLE list by M. Cooper and Alan Beale, filtered to words of length 2–15 for the board. Official US and international tournament lists differ. [Source file](https://github.com/dolph/dictionary/blob/233d25a/enable1.txt) · [Authors’ documentation](https://github.com/BartMassey/wordlists/blob/main/README-enable2k.txt) · [Hasbro rules](https://www.hasbro.com/common/instruct/Scrabble%2CStandard.PDF)

Use the project Python environment to run `python -B test_rules.py` for local tests. The hosted entry point is `pilot.py`. After a run, `python -B review.py EVALUATION_ID` downloads the transcript, reconstructs all 24 turns and compares against a reproducible greedy reference player. The reference searches legal words of length two through four, considers all positions and exact blank substitutions, and picks the highest immediate score. Both players start with identical bags per game.

## Legal-choice experiment

One fixed Qwen 3.6 35B policy plays nine sequential eight-turn games. The first three bags repeat the pilot's seeds. Six prespecified fresh bags supply the primary comparison. No bag order or cross-game memory is sent to the player. Each option shows its location, exact points and remaining rack before drawing. At most seven distinct words are offered: the four highest-scoring words, followed by options with distinct rack leaves. For each word the generator keeps one highest-scoring placement. It searches words of up to seven letters and validates all crossing words against ENABLE. The shared referee uses the same menu for the model and its greedy control. When no placement is found it exchanges the rack if allowed or passes. Menu order is hashed from public state; it conveys no ranking. A fallback pass after two invalid responses is explicitly logged.

The primary measure is the sum of model points minus greedy points over the six fresh bags, with each bag compared separately. Both policies start with the same bag order. Their boards and subsequent rack draws can diverge as a consequence of their choices. Scores on the first three bags are descriptive because the move generator and interface changed from the pilot. The evaluation updates no model weights.

The first legal-menu attempt used 12 output tokens per turn and ended before recording a move. The corrected protocol requests an explicit PICK and allows 1,024 tokens per reply. A completed platform run may still contain a truncated, ungraded trajectory; the explorer displays that ending. Raw trajectory exports are under `results/<trajectory_id>/moves.json`.

## Continuous games and model comparison

Each experiment has its own entry in the left navigation. Select a game to open its last recorded board. Replay game starts from turn one, pauses or resumes, and supports three playback speeds. Individual turns have shareable local URLs.

The Qwen full-bag trial uses one board until the bag and rack empty or a documented stopping condition is reached. Its legal-menu generator uses the public rack for endgame search. The same-seed greedy control is scored separately.

The open-word comparison gives Claude Opus 5.5, GPT-6 Astra, Gemini 3.1 Pro, GPT-6.1 Sol, Kimi K3 and GLM 5.3 five matched fresh bags. Independent games may run concurrently. Each player receives one rack at a time and a persistent board. WORD plays only the submitted word at its highest-scoring legal position. PLAY lets the model specify that position itself; explicit invalid placements are rejected. Every word must come from the model. Up to two corrections precede a forced pass. The scoreboard sums five final scores, shows clearance and remaining tiles, and excludes interrupted games from a complete five-game total. Six consecutive scoreless turns are recorded as a stall. All 30 tasks use low reasoning effort, a 4,096-token turn ceiling and per-game limits of 300,000 input tokens and 32,000 output tokens.

## Reading the actual messages

Choose a game and turn, then open **Read the exact messages**. Each entry includes the instructions, the board and rack shown to the player, and the player’s visible reply in the original wording. The selector includes correction attempts, strategy notes and cut-off calls. The server reads each conversation from the hosted steps and stores it alongside the board events in `results/<trajectory_id>/conversation.json`. Local greedy games make no model calls.

The follow-up six-game pilot reuses the earlier first game’s draw order. A model can submit up to three moves in preference order, and the game applies the first legal choice. Each reply may use up to 12,000 output tokens. The full game allows up to 120,000 output tokens and 200,000 input tokens per model. A score and a completed 100-tile board are recorded separately. The site groups these games under **Six models can give backup words**.

Word checks appear next to each move, and the homepage has a word search. ENABLE supplied the rulings during play. For comparison, the local dictionary cache records the dated verdict of Merriam-Webster’s U.S. home Scrabble checker. Meanings come from Princeton WordNet 3.0, Wiktionary, and short editorial explanations. To include words from newly fetched games, run `.venv/bin/python -B glossary.py --wordnet /path/to/wordnet.zip` with the [WordNet 3.0 archive distributed by NLTK](https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip). The site can display cached meanings and dictionary checks offline.

## Retrying a game that stopped early

The original six-model scoreboard keeps each of the 18 first-attempt final scores. It uses a labeled retry for each of the 12 interrupted games when one is available. Select a score to see the attempt that supplied it. The original player entries and original turn links still open the original records. The one-game backup-word pilot has its own scoreboard.

The four retry evaluations start from the same five tile orders and use the original single-move instructions. GLM and Kimi each replay all five games. Sol replays game 1, and Gemini replays game 2. Each model has a 32,768-token reply allowance and a 200,000-token game allowance for output. The game also caps input at 200,000 tokens. Keep the first normally finished score for each game. A reply cut off before a move produces a partial replay and no final score.

## Inkling and DeepSeek

Inkling 2 Mini, Inkling 2 Small and DeepSeek V4.1 Flash each play all five original tile orders once. They use the same single-move instructions and larger allowances as the retries. Each player chooses its own word and can specify its position. The board stays in place between turns. The local site's **Inkling and DeepSeek choose their own words** page shows the scores separately from the first six models. Select a game to replay its moves. Hover over or tap a played tile to see when each word through that square scored and how many points it earned.

### Permissive Play

The same three players get up to seven legal choices on each of the same five bags. Send a menu number, a listed word, or a ranked list. The first recognized choice is played. A complete but unrecognized reply uses the highest-scoring menu item. AUTO delegates the remaining turns. Single-option turns require no call. When the remaining game allowance cannot cover the next call, the referee finishes the game from the menu. A cut-off reply ends the trajectory as truncated. Endgame choices use the existing bounded clearance search once the bag empties.

The reported score includes referee moves. Each turn records the menu, model reply if any, and move source. The replay shows how many moves the model directly selected. Run `.venv/bin/python permissive_play.py` for the one-game managed diagnostic. After verifying its ending, score and replay, use the same command with `--batch` for the three five-game runs. The diagnostic is excluded from the comparison.
