from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional

from .rules import TableRules
from .cards import draw_card, TEN_RANKS
from .hand import hand_total, is_blackjack, is_bust


class Action(Enum):
    HIT = auto()
    STAND = auto()
    DOUBLE = auto()
    SPLIT = auto()
    SURRENDER = auto()


@dataclass
class GameSnapshot:
    dealer_cards: List[str]
    hidden_dealer_hole: Optional[str]
    player_hands: List[List[str]]
    hand_bets: List[int]
    has_doubled: List[bool]
    has_stood: List[bool]
    surrendered: List[bool]
    active_hand_idx: int
    is_complete: bool


@dataclass
class GameState:
    rules: TableRules
    shoe: List[str]
    dealer_cards: List[str]
    hidden_dealer_hole: Optional[str]
    player_hands: List[List[str]]
    hand_bets: List[int]
    has_doubled: List[bool]
    has_stood: List[bool]
    surrendered: List[bool]
    active_hand_idx: int = 0
    is_complete: bool = False
    history: List[GameSnapshot] = field(default_factory=list)

    def clone(self) -> "GameState":
        return copy.deepcopy(self)

    def snapshot(self) -> None:
        self.history.append(
            GameSnapshot(
                dealer_cards=list(self.dealer_cards),
                hidden_dealer_hole=self.hidden_dealer_hole,
                player_hands=[list(h) for h in self.player_hands],
                hand_bets=list(self.hand_bets),
                has_doubled=list(self.has_doubled),
                has_stood=list(self.has_stood),
                surrendered=list(self.surrendered),
                active_hand_idx=self.active_hand_idx,
                is_complete=self.is_complete,
            )
        )

    def rewind(self, index: int) -> None:
        if index < 0 or index >= len(self.history):
            raise IndexError("Invalid history index")
        snap = self.history[index]
        self.dealer_cards = list(snap.dealer_cards)
        self.hidden_dealer_hole = snap.hidden_dealer_hole
        self.player_hands = [list(h) for h in snap.player_hands]
        self.hand_bets = list(snap.hand_bets)
        self.has_doubled = list(snap.has_doubled)
        self.has_stood = list(snap.has_stood)
        self.surrendered = list(snap.surrendered)
        self.active_hand_idx = snap.active_hand_idx
        self.is_complete = snap.is_complete
        self.history = self.history[: index + 1]

    def all_hands_finished(self) -> bool:
        for i, cards in enumerate(self.player_hands):
            if self.surrendered[i]:
                continue
            if is_bust(cards):
                continue
            if self.has_stood[i] or self.has_doubled[i]:
                # doubled hand auto-stands after a single draw
                continue
            # If a hand hasn't stood/doubled and isn't bust/surrendered, not done
            return False
        return True

    def advance_to_next_hand(self) -> None:
        # Move to next unfinished hand; if none, finish dealer and mark complete
        next_idx = self.active_hand_idx
        num = len(self.player_hands)
        while True:
            next_idx += 1
            if next_idx >= num:
                # No more hands to act; dealer resolves if needed
                self.finish_after_player()
                return
            if not self.surrendered[next_idx] and not is_bust(self.player_hands[next_idx]) and not self.has_stood[next_idx]:
                self.active_hand_idx = next_idx
                return

    # --- Rules and flow ---

    def legal_actions(self) -> List[Action]:
        if self.is_complete:
            return []
        idx = self.active_hand_idx
        hand = self.player_hands[idx]
        # Natural blackjack: no actions; hand is terminal
        if len(hand) == 2 and is_blackjack(hand):
            return []
        actions: List[Action] = []

        if self.surrendered[idx] or is_bust(hand) or self.has_stood[idx]:
            return []

        actions.extend([Action.HIT, Action.STAND])

        # Double rules: only on two cards unless allow_double_after_hit
        if self.rules.allow_double and not self.has_doubled[idx]:
            if self.rules.allow_double_after_hit or len(hand) == 2:
                actions.append(Action.DOUBLE)

        # Split rules: pair and split availability
        if (
            self.rules.allow_split
            and len(hand) == 2
            and hand[0].upper() == hand[1].upper()
        ):
            # Limit resplits: default single split unless rules allow
            if self.rules.allow_resplit or len(self.player_hands) == 1:
                actions.append(Action.SPLIT)

        # Late surrender: only as first action on two-card hand
        if self.rules.allow_surrender and len(hand) == 2 and not self.has_doubled[idx]:
            actions.append(Action.SURRENDER)

        return actions

    def step(self, action: Action, rng: Optional[random.Random] = None) -> None:
        rng = rng or random.Random()
        self.snapshot()

        idx = self.active_hand_idx
        hand = self.player_hands[idx]

        if action == Action.HIT:
            hand.append(draw_card(self.shoe))
            if is_bust(hand):
                self.advance_to_next_hand()
        elif action == Action.DOUBLE:
            self.has_doubled[idx] = True
            self.hand_bets[idx] *= 2
            hand.append(draw_card(self.shoe))
            # Double implies stand after one card
            if not is_bust(hand):
                self.has_stood[idx] = True
            self.advance_to_next_hand()
        elif action == Action.STAND:
            self.has_stood[idx] = True
            self.advance_to_next_hand()
        elif action == Action.SPLIT:
            # Create two hands from the pair
            card1, card2 = hand[0], hand[1]
            # Replace current hand with first split hand
            self.player_hands[idx] = [card1]
            # Insert new hand right after current
            self.player_hands.insert(idx + 1, [card2])
            # Duplicate bet
            bet = self.hand_bets[idx]
            self.hand_bets.insert(idx + 1, bet)
            # Flags for both hands
            self.has_doubled[idx] = False
            self.has_stood[idx] = False
            self.surrendered[idx] = False
            self.has_doubled.insert(idx + 1, False)
            self.has_stood.insert(idx + 1, False)
            self.surrendered.insert(idx + 1, False)
            # Deal one card to each split hand immediately for simplicity
            self.player_hands[idx].append(draw_card(self.shoe))
            self.player_hands[idx + 1].append(draw_card(self.shoe))
            # Stay on current hand to continue decisions
        elif action == Action.SURRENDER:
            # Late surrender: forfeit half bet
            self.surrendered[idx] = True
            self.has_stood[idx] = True
            self.advance_to_next_hand()
        else:
            raise ValueError(f"Unsupported action: {action}")

    def finish_after_player(self, rng: Optional[random.Random] = None) -> None:
        if self.is_complete:
            return
        # If at least one hand not bust/surrendered, dealer should play out
        needs_dealer = any(
            (not self.surrendered[i]) and (not is_bust(h)) for i, h in enumerate(self.player_hands)
        )
        if needs_dealer:
            self.dealer_play(rng)
        self.is_complete = True

    def dealer_play(self, rng: Optional[random.Random] = None) -> None:
        rng = rng or random.Random()
        while len(self.dealer_cards) < 2:
            if self.hidden_dealer_hole is not None:
                self.dealer_cards.append(self.hidden_dealer_hole)
                self.hidden_dealer_hole = None
            else:
                self.dealer_cards.append(draw_card(self.shoe))
        while True:
            total, soft = hand_total(self.dealer_cards)
            if total > 21:
                break
            if self.rules.dealer_hits_soft_17:
                if total < 17 or (total == 17 and soft):
                    self.dealer_cards.append(draw_card(self.shoe))
                    continue
            else:
                if total < 17:
                    self.dealer_cards.append(draw_card(self.shoe))
                    continue
            break

    def outcome_units(self) -> float:
        # Resolve total outcome across all hands
        total_units = 0.0

        # Natural BJ at initial deal (only if one hand, two cards) vs dealer BJ
        initial_hand = (
            len(self.history) == 0
            and len(self.player_hands) == 1
            and len(self.player_hands[0]) == 2
            and len(self.dealer_cards) == 2
        )
        if initial_hand:
            player_bj = is_blackjack(self.player_hands[0])
            dealer_bj = is_blackjack(self.dealer_cards)
            if player_bj or dealer_bj:
                if player_bj and dealer_bj:
                    return 0.0
                if player_bj:
                    return self.hand_bets[0] * self.rules.blackjack_payout
                if dealer_bj:
                    return -float(self.hand_bets[0])

        dealer_bust = is_bust(self.dealer_cards)
        dealer_total, _ = hand_total(self.dealer_cards)

        for i, hand in enumerate(self.player_hands):
            bet = float(self.hand_bets[i])
            if self.surrendered[i]:
                total_units -= bet * 0.5
                continue
            if is_bust(hand):
                total_units -= bet
                continue
            ptotal, _ = hand_total(hand)
            if dealer_bust:
                total_units += bet
            else:
                if ptotal > dealer_total:
                    total_units += bet
                elif ptotal < dealer_total:
                    total_units -= bet
                else:
                    total_units += 0.0

        return total_units


# --- Utilities for dealing and starting hands ---

def deal_initial_hands(rules: TableRules, shoe: List[str], rng: Optional[random.Random] = None) -> GameState:
    rng = rng or random.Random()
    dealer = [draw_card(shoe)]  # upcard
    player = [draw_card(shoe), draw_card(shoe)]

    # Dealer peeks: if upcard is A or Ten-value, draw hole and check natural
    if rules.dealer_peeks and (dealer[0] == "A" or dealer[0] in TEN_RANKS):
        hole = draw_card(shoe)
        # If dealer has BJ, reveal; otherwise keep hole hidden
        if is_blackjack([dealer[0], hole]):
            state = GameState(
                rules=rules,
                shoe=shoe,
                dealer_cards=[dealer[0], hole],
                hidden_dealer_hole=None,
                player_hands=[player],
                hand_bets=[1],
                has_doubled=[False],
                has_stood=[False],
                surrendered=[False],
            )
            state.is_complete = True
            return state
        # No blackjack: keep the hole card hidden until dealer play
        state = GameState(
            rules=rules,
            shoe=shoe,
            dealer_cards=dealer,
            hidden_dealer_hole=hole,
            player_hands=[player],
            hand_bets=[1],
            has_doubled=[False],
            has_stood=[False],
            surrendered=[False],
        )
        return state

    state = GameState(
        rules=rules,
        shoe=shoe,
        dealer_cards=dealer,
        hidden_dealer_hole=None,
        player_hands=[player],
        hand_bets=[1],
        has_doubled=[False],
        has_stood=[False],
        surrendered=[False],
    )
    # Immediate resolution for player natural BJ when dealer upcard is not A/Ten (no peek needed)
    if is_blackjack(player):
        state.is_complete = True
    return state

