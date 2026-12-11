import random
import tkinter as tk
import unittest

from ruleta import (
    RED_NUMBERS,
    WHEEL_ORDER,
    RouletteApp,
    RouletteGame,
    bet_payout_ratio_text,
    covered_numbers,
    is_winning_bet,
    number_color,
)


class TestRouletteRules(unittest.TestCase):
    def test_wheel_has_all_37_unique_numbers(self) -> None:
        self.assertEqual(len(WHEEL_ORDER), 37)
        self.assertEqual(set(WHEEL_ORDER), set(range(37)))
        self.assertEqual(len(RED_NUMBERS), 18)
        blacks = [n for n in range(1, 37) if number_color(n) == "black"]
        self.assertEqual(len(blacks), 18)
        self.assertEqual(number_color(0), "green")

    def test_straight_bet_payout(self) -> None:
        self.assertEqual(is_winning_bet(("straight", 17), 17), (True, 36))
        self.assertEqual(is_winning_bet(("straight", 0), 0), (True, 36))
        self.assertEqual(is_winning_bet(("straight", 17), 18), (False, 0))

    def test_zero_loses_outside_dozen_and_column_bets(self) -> None:
        for key in [
            ("dozen", 1),
            ("column", 1),
            ("outside", "low"),
            ("outside", "high"),
            ("outside", "even"),
            ("outside", "odd"),
            ("outside", "red"),
            ("outside", "black"),
        ]:
            self.assertEqual(is_winning_bet(key, 0), (False, 0))

    def test_dozens_and_columns(self) -> None:
        self.assertEqual(is_winning_bet(("dozen", 1), 12), (True, 3))
        self.assertEqual(is_winning_bet(("dozen", 2), 13), (True, 3))
        self.assertEqual(is_winning_bet(("dozen", 3), 36), (True, 3))
        self.assertEqual(is_winning_bet(("column", 1), 34), (True, 3))
        self.assertEqual(is_winning_bet(("column", 2), 35), (True, 3))
        self.assertEqual(is_winning_bet(("column", 3), 36), (True, 3))

    def test_outside_bets(self) -> None:
        self.assertEqual(is_winning_bet(("outside", "red"), 32), (True, 2))
        self.assertEqual(is_winning_bet(("outside", "black"), 32), (False, 0))
        self.assertEqual(is_winning_bet(("outside", "even"), 24), (True, 2))
        self.assertEqual(is_winning_bet(("outside", "odd"), 23), (True, 2))
        self.assertEqual(is_winning_bet(("outside", "low"), 18), (True, 2))
        self.assertEqual(is_winning_bet(("outside", "high"), 19), (True, 2))

    def test_covered_numbers_and_ratios(self) -> None:
        self.assertEqual(covered_numbers(("straight", 0)), frozenset({0}))
        self.assertEqual(covered_numbers(("dozen", 1)), frozenset(range(1, 13)))
        self.assertEqual(covered_numbers(("outside", "red")), RED_NUMBERS)
        self.assertEqual(bet_payout_ratio_text(("straight", 17)), "35:1")
        self.assertEqual(bet_payout_ratio_text(("dozen", 2)), "2:1")
        self.assertEqual(bet_payout_ratio_text(("outside", "even")), "1:1")


class TestRouletteGame(unittest.TestCase):
    def test_bet_lifecycle_and_spin(self) -> None:
        game = RouletteGame(balance=1000, rng=random.Random(42))
        self.assertTrue(game.place_bet(("straight", 17), 100))
        self.assertTrue(game.place_bet(("outside", "black"), 200))
        self.assertEqual(game.balance, 700)
        self.assertEqual(game.total_bet, 300)

        # Undo poslední sázky
        self.assertTrue(game.undo_last_bet())
        self.assertEqual(game.balance, 900)
        self.assertEqual(game.total_bet, 100)

        # Zdvojnásobení
        self.assertTrue(game.double_bets())
        self.assertEqual(game.balance, 800)
        self.assertEqual(game.total_bet, 200)

        # Vyhodnocení výherního čísla 17 (200 * 36 = 7200)
        payout, net = game.resolve_spin(17)
        self.assertEqual(payout, 7200)
        self.assertEqual(net, 7000)
        self.assertEqual(game.balance, 8000)
        self.assertEqual(game.total_bet, 0)
        self.assertEqual(game.history, [17])

        # Zopakování minulé sázky
        self.assertTrue(game.repeat_last_bets())
        self.assertEqual(game.total_bet, 200)
        self.assertEqual(game.balance, 7800)

        # Vymazání
        self.assertEqual(game.clear_bets(), 200)
        self.assertEqual(game.balance, 8000)

    def test_insufficient_balance_rejected(self) -> None:
        game = RouletteGame(balance=50)
        self.assertFalse(game.place_bet(("straight", 5), 100))
        self.assertEqual(game.balance, 50)
        self.assertTrue(game.place_bet(("straight", 5), 50))
        self.assertFalse(game.double_bets())


class TestRouletteUISmoke(unittest.TestCase):
    def test_ui_instantiates_and_draws(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            app = RouletteApp(root)
            self.assertEqual(len(app.spot_boxes), 49)
            self.assertEqual(len(app.chip_rack_boxes), 5)
            app.hovered_spot = ("dozen", 2)
            app.game.place_bet(("outside", "red"), 25)
            app.game.place_bet(("straight", 17), 200)
            app._select_chip(100)
            app._draw_table()
            app._draw_wheel()
            app._draw_history()

            # Simulace dokončení roztočení kola
            app.spinning = True
            app.anim_outcome = 32
            app.anim_total_steps = 10
            app.anim_step = 9
            app.anim_start_wheel = 0.0
            app.anim_wheel_travel = 1080.0
            app.anim_start_rel = 2520.0
            app._animate_step()

            self.assertFalse(app.spinning)
            self.assertEqual(app.game.history[0], 32)
            self.assertEqual(app.game.balance, 825)
            root.update_idletasks()
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
