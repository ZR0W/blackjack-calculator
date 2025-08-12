from __future__ import annotations

import copy
import random
from dataclasses import dataclass
import time
from typing import Dict, Optional

from .game import Action, GameState
from .strategy import BasicStrategy, play_player_policy_to_completion


@dataclass
class ActionStats:
    action: Action
    trials: int
    wins: int
    losses: int
    pushes: int
    ev_units: float

    @property
    def win_pct(self) -> float:
        if self.trials == 0:
            return 0.0
        return self.wins / self.trials


def simulate_after_action_once(base_state: GameState, action: Action, rng: random.Random) -> float:
    # Clone state, apply chosen action, then finish hand with basic strategy
    state = copy.deepcopy(base_state)
    # Shuffle remaining unknown cards to avoid deterministic repeat of the same shoe order
    rng.shuffle(state.shoe)
    state.step(action, rng)
    if not state.is_complete:
        policy = BasicStrategy()
        play_player_policy_to_completion(state, policy)
    return state.outcome_units()


def evaluate_actions(
    state: GameState,
    trials: int = 20000,
    rng_seed: Optional[int] = None,
    max_seconds: Optional[float] = None,
) -> Dict[Action, ActionStats]:
    rng = random.Random(rng_seed)
    legal = state.legal_actions()
    results: Dict[Action, ActionStats] = {
        a: ActionStats(action=a, trials=0, wins=0, losses=0, pushes=0, ev_units=0.0)
        for a in legal
    }
    if not legal:
        return results

    start = time.perf_counter()
    for _ in range(trials):
        if max_seconds is not None and (time.perf_counter() - start) >= max_seconds:
            break
        for action in legal:
            outcome = simulate_after_action_once(state, action, rng)
            stats = results[action]
            stats.trials += 1
            if outcome > 0:
                stats.wins += 1
            elif outcome < 0:
                stats.losses += 1
            else:
                stats.pushes += 1
            stats.ev_units += outcome

    return results


def pick_best_action(results: Dict[Action, ActionStats]) -> Optional[ActionStats]:
    if not results:
        return None
    # Choose by highest EV; tie-breaker on win_pct
    best: Optional[ActionStats] = None
    for stats in results.values():
        if best is None:
            best = stats
            continue
        if stats.ev_units > best.ev_units:
            best = stats
        elif stats.ev_units == best.ev_units and stats.win_pct > best.win_pct:
            best = stats
    return best

