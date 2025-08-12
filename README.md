### Blackjack Calculator

A Python-based Blackjack calculator and simulator with:

- **Advisor**: Given a current game state (dealer upcard, player cards), suggests the statistically best action among hit/stand/double/split/surrender using Monte Carlo rollouts, and reports win rates and EV per action.
- **Stateful game**: Step through a hand, update after each action, and time-travel back to any previous state.
- **Strategy simulation**: Define a strategy and simulate X hands to measure win rate/EV.

Assumptions (configurable in code):
- Dealer stands on soft 17 (S17)
- Blackjack pays 3:2
- Dealer peeks on A/10 upcard
- Splits allowed (single split by default; resplit can be enabled)
- Doubles allowed on any two cards (DAS supported)
- Late surrender supported

### Quick start

1) Create a virtual environment (no external deps required):

```powershell
python -m venv .venv
. .\\.venv\\Scripts\\Activate.ps1
```

2) Run advisor on a specific state:

```powershell
python -m blackjack advise --dealer 10 --player 9 7 --trials 20000
```

3) Start interactive session (step through a hand and time-travel history):

```powershell
python -m blackjack interactive
```

4) Strategy simulation:

```powershell
python -m blackjack simulate --strategy basic --hands 100000 --decks 6
```

### Help

Show general help and subcommand-specific options:

```powershell
python -m blackjack --help
python -m blackjack advise --help
python -m blackjack interactive --help
python -m blackjack simulate --help
```

### Notes
- Ranks: A,2,3,4,5,6,7,8,9,10,J,Q,K (case-insensitive)
- You can change rules (S17/H17, DAS, split/resplit, surrender, num decks, blackjack payout) in `blackjack/rules.py`.
- Basic strategy is implemented for hit/stand/double, common pair splits, and simple late surrender heuristics.

