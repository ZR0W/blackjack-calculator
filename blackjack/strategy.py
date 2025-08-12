from __future__ import annotations

from .game import Action, GameState
from .hand import hand_total


class BasicStrategy:
    """Simplified basic strategy for S17, no surrender, no splits.

    This covers hit/stand/double decisions only.
    """

    def decide(self, state: GameState) -> Action:
        legal = state.legal_actions()
        dealer_up = state.dealer_cards[0]
        hand = state.player_hands[state.active_hand_idx]
        player_total, is_soft = hand_total(hand)

        def can_double() -> bool:
            return Action.DOUBLE in legal

        up = 11 if dealer_up == "A" else (10 if dealer_up in {"10", "J", "Q", "K"} else int(dealer_up))

        # Pair splitting rules (simplified common chart)
        if len(hand) == 2 and hand[0].upper() == hand[1].upper() and Action.SPLIT in legal:
            rank = hand[0].upper()
            if rank in {"A", "8"}:
                return Action.SPLIT
            if rank in {"10", "J", "Q", "K"}:
                pass  # never split tens
            elif rank == "9":
                if up in {2, 3, 4, 5, 6, 8, 9}:
                    return Action.SPLIT
            elif rank == "7":
                if up in {2, 3, 4, 5, 6, 7}:
                    return Action.SPLIT
            elif rank == "6":
                if up in {2, 3, 4, 5, 6}:
                    return Action.SPLIT
            elif rank == "4":
                if up in {5, 6}:
                    return Action.SPLIT
            elif rank in {"2", "3"}:
                if up in {2, 3, 4, 5, 6, 7}:
                    return Action.SPLIT

        # Late surrender (very simplified): surrender 16 vs 9-A, 15 vs 10
        if Action.SURRENDER in legal:
            if not is_soft and player_total == 16 and up in {9, 10, 11}:
                return Action.SURRENDER
            if not is_soft and player_total == 15 and up == 10:
                return Action.SURRENDER

        if is_soft:
            # Soft totals (A, X)
            # Very simplified table (S17):
            # A9: Stand
            # A8: Stand (double vs 6)
            # A7: Double vs 2-6, Stand vs 7-8, Hit vs 9-A
            # A6: Double vs 3-6 else Hit
            # A5/A4: Double vs 4-6 else Hit
            # A3/A2: Double vs 5-6 else Hit
            if player_total >= 20:
                return Action.STAND
            if player_total == 19:
                if up == 6 and can_double():
                    return Action.DOUBLE
                return Action.STAND
            if player_total == 18:
                if up in {2, 3, 4, 5, 6} and can_double():
                    return Action.DOUBLE
                if up in {7, 8}:
                    return Action.STAND
                return Action.HIT
            if player_total == 17:
                if up in {3, 4, 5, 6} and can_double():
                    return Action.DOUBLE
                return Action.HIT
            if player_total in {15, 16}:  # A4/A5
                if up in {4, 5, 6} and can_double():
                    return Action.DOUBLE
                return Action.HIT
            if player_total in {13, 14}:  # A2/A3
                if up in {5, 6} and can_double():
                    return Action.DOUBLE
                return Action.HIT
            return Action.HIT
        else:
            # Hard totals
            if player_total <= 8:
                return Action.HIT
            if player_total == 9:
                if up in {3, 4, 5, 6} and can_double():
                    return Action.DOUBLE
                return Action.HIT
            if player_total == 10:
                if up in {2, 3, 4, 5, 6, 7, 8, 9} and can_double():
                    return Action.DOUBLE
                return Action.HIT
            if player_total == 11:
                if up != 11 and can_double():  # double vs anything except Ace
                    return Action.DOUBLE
                return Action.HIT
            if player_total == 12:
                if up in {4, 5, 6}:
                    return Action.STAND
                return Action.HIT
            if 13 <= player_total <= 16:
                if up in {2, 3, 4, 5, 6}:
                    return Action.STAND
                return Action.HIT
            # 17+
            return Action.STAND


def play_player_policy_to_completion(state: GameState, policy: BasicStrategy) -> None:
    # Drive decisions until the hand (including all split hands) is complete
    while not state.is_complete:
        legal = state.legal_actions()
        if not legal:
            # No actions available on current hand; try to finish if all done
            state.finish_after_player()
            break
        decision = policy.decide(state)
        state.step(decision)

