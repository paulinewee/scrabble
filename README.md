# how well do models do on scrabble?

Can a language model beat Greedy at solo Scrabble? Greedy always takes the move worth the most points right now. I gave each player the same bags of letters and saved every turn so you can watch their boards diverge.

I demoed Solo Scrabble at Trajectory RL Night in San Francisco on December 2, 2026.

[Play a game](https://soloscrabble.vercel.app/#play) · [Watch a replay](https://soloscrabble.vercel.app/#boards) · [Compare the models](https://soloscrabble.vercel.app/#experiment=everyone&view=compare)

## What happened?

I started by asking models to come up with their own words. Some spent their whole reply trying to find a legal move. So I had the referee offer a few legal moves, show their scores, and ask for a number.

All ten models beat Greedy’s total on the first five bags. Then I tried ten fresh bags. This time Greedy finished just eight points behind GPT-6 Astra across the whole series. [See the rematch](https://soloscrabble.vercel.app/#experiment=repeat&view=results)

I also trained Inkling 2 Small on moves from winning games, then gave it fresh bags to see what carried over. [See the training results](https://soloscrabble.vercel.app/#experiment=winningBoards&view=results)

## Run it locally

From the repo root, build the site with Python 3.11 or newer. The saved games work offline.

```sh
python3 build_site.py
python3 -m http.server 8000 --directory dist
```

Open [the local site](http://localhost:8000/). To sync new runs from Trajectory, install [the dependencies](requirements.txt) and run `python3 serve.py`. Run the tests with `python3 -m unittest discover`.

## Find your way around

- [Experiments](experiments/) contains the game launchers and the players I compare against. [Winning boards](winning_boards/) and the [Quackle study](quackle_study/) contain the training and strategy experiments.
- [Runtime](runtime/) has the referee, dictionary, and move generator.
- [Results](results/) holds the recorded games. [Replays](replays/) verifies them and prepares them for the [viewer](viewer/).
