from __future__ import annotations

import argparse
import random

from .rules import TableRules
from .cards import build_shoe, remove_known_cards_from_shoe
from .game import GameState, Action, deal_initial_hands
from .strategy import BasicStrategy, play_player_policy_to_completion
from .advisor import evaluate_actions, pick_best_action


def parse_rank(token: str) -> str:
    t = token.strip().upper()
    if t in {"A", "J", "Q", "K", "10", "2", "3", "4", "5", "6", "7", "8", "9"}:
        return t
    raise argparse.ArgumentTypeError(f"Invalid rank: {token}")


def cmd_advise(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    rules = TableRules(num_decks=args.decks)
    shoe = build_shoe(rules.num_decks, rng)

    dealer_up = parse_rank(args.dealer)
    player_cards = [parse_rank(c) for c in args.player]
    known = [dealer_up] + player_cards
    remove_known_cards_from_shoe(shoe, known)

    state = GameState(
        rules=rules,
        shoe=shoe,
        dealer_cards=[dealer_up],
        player_hands=[player_cards],
        hand_bets=[1],
        has_doubled=[False],
        has_stood=[False],
        surrendered=[False],
    )
    results = evaluate_actions(state, trials=args.trials, rng_seed=args.seed)
    best = pick_best_action(results)

    print(f"Dealer upcard: {dealer_up} | Player: {' '.join(player_cards)}")
    for action, stats in results.items():
        ev = stats.ev_units / max(1, stats.trials)
        print(f"- {action.name:6s} | win%={stats.win_pct:.3f} | EV/hand={ev:.4f} | trials={stats.trials}")
    if best:
        best_ev = best.ev_units / max(1, best.trials)
        print(f"Best action: {best.action.name} (EV {best_ev:.4f}, win% {best.win_pct:.3f})")


def cmd_interactive(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    rules = TableRules(num_decks=args.decks)
    shoe = build_shoe(rules.num_decks, rng)

    state = deal_initial_hands(rules, shoe, rng)
    # Session stats
    session_total = 0.0
    session_hands = 0
    session_wins = 0
    session_losses = 0
    session_pushes = 0
    policy = BasicStrategy()

    print("Interactive Blackjack. Commands: hit, stand, double, split, surrender, advise, history, back <n>, show, stats, reset, quit")
    while True:
        active = state.active_hand_idx
        hands_str = " | ".join(
            [f"H{i}{'*' if i==active else ''}:{state.player_hands[i]}(bet={state.hand_bets[i]})" for i in range(len(state.player_hands))]
        )
        # Show only upcard unless dealer blackjack is revealed
        dealer_display = state.dealer_cards if len(state.dealer_cards) > 1 else [state.dealer_cards[0]]
        print(f"Dealer: {dealer_display} || {hands_str}")
        if state.is_complete:
            outcome = state.outcome_units()
            session_total += outcome
            session_hands += 1
            if outcome > 0:
                session_wins += 1
            elif outcome < 0:
                session_losses += 1
            else:
                session_pushes += 1
            print(f"Hand complete. Outcome (units): {outcome:+.2f}")
            print(
                f"Session total: {session_total:+.2f} | Hands={session_hands} | W/L/P={session_wins}/{session_losses}/{session_pushes}"
            )
            print("Dealing new hand...\n")
            state = deal_initial_hands(rules, shoe, rng)
            continue
        try:
            cmd = input("> ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting interactive.")
            break
        if cmd in {"q", "quit", "exit"}:
            break
        if cmd == "show":
            continue
        if cmd == "stats":
            print(
                f"Session total: {session_total:+.2f} | Hands={session_hands} | W/L/P={session_wins}/{session_losses}/{session_pushes}"
            )
            continue
        if cmd == "reset":
            session_total = 0.0
            session_hands = 0
            session_wins = 0
            session_losses = 0
            session_pushes = 0
            print("Session stats reset.")
            continue
        if cmd == "advise":
            try:
                print("Computing advice...")
                res = evaluate_actions(state, trials=args.trials, rng_seed=args.seed, max_seconds=2.0)
                if not res:
                    print("No legal actions available right now.")
                best = pick_best_action(res)
                for a, s in res.items():
                    ev = s.ev_units / max(1, s.trials)
                    print(f"- {a.name:6s} | win%={s.win_pct:.3f} | EV/hand={ev:.4f} | trials={s.trials}")
                if best:
                    best_ev = best.ev_units / max(1, best.trials)
                    print(f"Best: {best.action.name} (EV {best_ev:.4f}, win% {best.win_pct:.3f})")
            except Exception as e:
                print(f"Advice failed: {e}")
            continue
        if cmd == "history":
            for i, snap in enumerate(state.history):
                print(f"[{i}] dealer={snap.dealer_cards} active={snap.active_hand_idx} hands={snap.player_hands} bets={snap.hand_bets}")
            continue
        if cmd.startswith("back"):
            parts = cmd.split()
            if len(parts) == 2 and parts[1].isdigit():
                idx = int(parts[1])
                if idx < len(state.history):
                    state.rewind(idx)
                else:
                    print("Invalid history index")
            else:
                print("Usage: back <index>")
            continue
        if cmd == "hit":
            state.step(Action.HIT, rng)
            continue
        if cmd == "stand":
            state.step(Action.STAND, rng)
            continue
        if cmd == "double":
            if Action.DOUBLE in state.legal_actions():
                try:
                    state.step(Action.DOUBLE, rng)
                except Exception as e:
                    print(f"Error during double: {e}")
            else:
                print("Double not allowed now")
            continue
        if cmd == "split":
            if Action.SPLIT in state.legal_actions():
                state.step(Action.SPLIT, rng)
            else:
                print("Split not allowed now")
            continue
        if cmd == "surrender":
            if Action.SURRENDER in state.legal_actions():
                state.step(Action.SURRENDER, rng)
            else:
                print("Surrender not allowed now")
            continue
        if cmd == "auto":
            # Play using basic policy
            play_player_policy_to_completion(state, policy)
            continue
        print("Unknown command")


def cmd_simulate(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    rules = TableRules(num_decks=args.decks)

    wins = losses = pushes = 0
    total_ev = 0.0

    policy = BasicStrategy()

    for _ in range(args.hands):
        shoe = build_shoe(rules.num_decks, rng)
        state = deal_initial_hands(rules, shoe, rng)

        # If dealer had natural BJ (with peek), state may already be complete
        if not state.is_complete:
            play_player_policy_to_completion(state, policy)
        outcome = state.outcome_units()
        total_ev += outcome
        if outcome > 0:
            wins += 1
        elif outcome < 0:
            losses += 1
        else:
            pushes += 1

    total = max(1, args.hands)
    print(f"Hands={args.hands} | win%={wins/total:.3f} | EV/hand={total_ev/total:.4f} | W/L/P={wins}/{losses}/{pushes}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="blackjack", description="Blackjack calculator and simulator")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("advise", help="Advise best action for a state")
    pa.add_argument("--dealer", required=True, type=parse_rank, help="Dealer upcard (e.g., A,10,9)")
    pa.add_argument("--player", required=True, nargs=2, type=parse_rank, help="Player two cards (e.g., 9 7)")
    pa.add_argument("--decks", type=int, default=6)
    pa.add_argument("--trials", type=int, default=20000)
    pa.add_argument("--seed", type=int, default=None)
    pa.set_defaults(func=cmd_advise)

    pi = sub.add_parser("interactive", help="Interactive play with advising and time-travel")
    pi.add_argument("--decks", type=int, default=6)
    pi.add_argument("--trials", type=int, default=3000)
    pi.add_argument("--seed", type=int, default=None)
    pi.set_defaults(func=cmd_interactive)

    ps = sub.add_parser("simulate", help="Simulate many hands with a strategy")
    ps.add_argument("--strategy", choices=["basic"], default="basic")
    ps.add_argument("--hands", type=int, default=100000)
    ps.add_argument("--decks", type=int, default=6)
    ps.add_argument("--seed", type=int, default=None)
    ps.set_defaults(func=cmd_simulate)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

