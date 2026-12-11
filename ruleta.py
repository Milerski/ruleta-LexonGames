"""Evropská ruleta – grafická hra v Tkinteru."""

from __future__ import annotations

import math
import random
import tkinter as tk
from dataclasses import dataclass, field
from tkinter import messagebox
from typing import Dict, FrozenSet, List, Optional, Tuple

# Pořadí čísel na standardním evropském kole (po směru hodinových ručiček od 0)
WHEEL_ORDER: Tuple[int, ...] = (
    0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10,
    5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26,
)

RED_NUMBERS = frozenset({
    1, 3, 5, 7, 9, 12, 14, 16, 18, 19,
    21, 23, 25, 27, 30, 32, 34, 36,
})

CHIP_VALUES: Tuple[Tuple[int, str, str], ...] = (
    (10, "#2563eb", "#eff6ff"),
    (25, "#15803d", "#f0fdf4"),
    (50, "#dc2626", "#fef2f2"),
    (100, "#1f2937", "#f3f4f6"),
    (500, "#7c3aed", "#f5f3ff"),
)

# Klíče sázek:
# - ("straight", n) pro číslo 0..36 -> výplata 35:1 (celkem 36x vklad)
# - ("dozen", 1|2|3) -> 2:1 (3x)
# - ("column", 1|2|3) -> 2:1 (3x), kde col=1 jsou čísla n%3==1, col=2 n%3==2, col=3 n%3==0
# - ("outside", "low"|"high"|"even"|"odd"|"red"|"black") -> 1:1 (2x)
BetKey = Tuple[str, object]


def number_color(num: int) -> str:
    """Vrátí barvu čísla na ruletě ('green', 'red', 'black')."""
    if num == 0:
        return "green"
    return "red" if num in RED_NUMBERS else "black"


def number_color_hex(num: int) -> str:
    """Vrátí hex barvu políčka pro dané číslo."""
    color = number_color(num)
    if color == "green":
        return "#19793b"
    if color == "red":
        return "#b91c1c"
    return "#161920"


def is_winning_bet(bet_key: BetKey, outcome: int) -> Tuple[bool, int]:
    """Vyhodnotí sázku vůči padlému číslu.

    Vrátí (vyhrála, celkový_násobek_návratu_včetně_vkladu).
    """
    kind, target = bet_key
    if kind == "straight":
        return (outcome == target, 36 if outcome == target else 0)

    if outcome == 0:
        return (False, 0)

    if kind == "dozen":
        if target == 1 and 1 <= outcome <= 12:
            return (True, 3)
        if target == 2 and 13 <= outcome <= 24:
            return (True, 3)
        if target == 3 and 25 <= outcome <= 36:
            return (True, 3)
        return (False, 0)

    if kind == "column":
        remainder = outcome % 3
        col = 3 if remainder == 0 else remainder
        return (col == target, 3 if col == target else 0)

    if kind == "outside":
        if target == "low":
            return (1 <= outcome <= 18, 2 if 1 <= outcome <= 18 else 0)
        if target == "high":
            return (19 <= outcome <= 36, 2 if 19 <= outcome <= 36 else 0)
        if target == "even":
            return (outcome % 2 == 0, 2 if outcome % 2 == 0 else 0)
        if target == "odd":
            return (outcome % 2 == 1, 2 if outcome % 2 == 1 else 0)
        if target == "red":
            return (outcome in RED_NUMBERS, 2 if outcome in RED_NUMBERS else 0)
        if target == "black":
            is_black = outcome not in RED_NUMBERS
            return (is_black, 2 if is_black else 0)

    raise ValueError(f"Neznámý typ sázky: {bet_key}")


def covered_numbers(bet_key: BetKey) -> FrozenSet[int]:
    """Vrátí množinu čísel na kole, která pokrývá daná sázka."""
    return frozenset(n for n in range(37) if is_winning_bet(bet_key, n)[0])


def bet_payout_ratio_text(bet_key: BetKey) -> str:
    """Vrátí přehledný poměr výplaty pro daný typ sázky."""
    kind = bet_key[0]
    if kind == "straight":
        return "35:1"
    if kind in ("dozen", "column"):
        return "2:1"
    return "1:1"


def format_bet_label(bet_key: BetKey) -> str:
    """Lidsky čitelný název sázky v češtině."""
    kind, target = bet_key
    if kind == "straight":
        return f"Číslo {target}"
    if kind == "dozen":
        return f"{target}. dvanáctka"
    if kind == "column":
        return f"{target}. řada (2:1)"
    names = {
        "low": "1–18 (Nízká)",
        "high": "19–36 (Vysoká)",
        "even": "Sudá",
        "odd": "Lichá",
        "red": "Červená",
        "black": "Černá",
    }
    return names.get(str(target), str(target))


@dataclass
class RouletteGame:
    """Stav hry a logika sázek evropské rulety."""

    balance: int = 1000
    bets: Dict[BetKey, int] = field(default_factory=dict)
    bet_history: List[Tuple[BetKey, int]] = field(default_factory=list)
    last_bets: Dict[BetKey, int] = field(default_factory=dict)
    history: List[int] = field(default_factory=list)
    rng: random.Random = field(default_factory=random.Random)

    @property
    def total_bet(self) -> int:
        return sum(self.bets.values())

    def place_bet(self, bet_key: BetKey, amount: int) -> bool:
        """Vsadí žetony na zvolené pole. Vrátí True, pokud se sázka podařila."""
        if amount <= 0 or amount > self.balance:
            return False
        self.balance -= amount
        self.bets[bet_key] = self.bets.get(bet_key, 0) + amount
        self.bet_history.append((bet_key, amount))
        return True

    def remove_bet_spot(self, bet_key: BetKey) -> int:
        """Odebere celou sázku z daného pole a vrátí žetony do zůstatku."""
        amount = self.bets.pop(bet_key, 0)
        if amount > 0:
            self.balance += amount
            self.bet_history = [item for item in self.bet_history if item[0] != bet_key]
        return amount

    def undo_last_bet(self) -> bool:
        """Vrátí poslední položený žeton."""
        if not self.bet_history:
            return False
        bet_key, amount = self.bet_history.pop()
        current = self.bets.get(bet_key, 0)
        if current <= amount:
            self.bets.pop(bet_key, None)
            self.balance += current
        else:
            self.bets[bet_key] = current - amount
            self.balance += amount
        return True

    def clear_bets(self) -> int:
        """Zruší všechny aktuální sázky a vrátí je do zůstatku."""
        refunded = self.total_bet
        self.balance += refunded
        self.bets.clear()
        self.bet_history.clear()
        return refunded

    def double_bets(self) -> bool:
        """Zdvojnásobí všechny aktuální sázky, pokud na to stačí zůstatek."""
        needed = self.total_bet
        if needed == 0 or needed > self.balance:
            return False
        self.balance -= needed
        for key in list(self.bets.keys()):
            amt = self.bets[key]
            self.bets[key] = amt * 2
            self.bet_history.append((key, amt))
        return True

    def repeat_last_bets(self) -> bool:
        """Zopakuje sázky z minulého kola."""
        if not self.last_bets:
            return False
        self.clear_bets()
        needed = sum(self.last_bets.values())
        if needed > self.balance:
            return False
        self.balance -= needed
        self.bets = dict(self.last_bets)
        self.bet_history = [(k, v) for k, v in self.last_bets.items()]
        return True

    def draw_outcome(self) -> int:
        """Náhodně vylosuje číslo 0–36."""
        return self.rng.choice(WHEEL_ORDER)

    def resolve_spin(self, outcome: int) -> Tuple[int, int]:
        """Vyhodnotí kolo pro dané číslo. Vrátí (celková_výplata, čistý_zisk)."""
        staked = self.total_bet
        payout = 0
        for bet_key, amount in self.bets.items():
            won, mult = is_winning_bet(bet_key, outcome)
            if won:
                payout += amount * mult

        self.balance += payout
        self.last_bets = dict(self.bets)
        self.bets.clear()
        self.bet_history.clear()
        self.history.insert(0, outcome)
        if len(self.history) > 14:
            self.history.pop()
        return payout, payout - staked


class RouletteApp:
    """Hlavní grafické okno hry Evropská ruleta."""

    BG_FELT = "#0b3b24"
    BG_DARK = "#071f14"
    BG_CARD = "#0b2e1e"
    BG_WOOD = "#2b1408"
    GOLD = "#d4af37"
    GOLD_LIGHT = "#f5d76e"
    TEXT_LIGHT = "#f8fafc"
    TEXT_MUTED = "#a7c4b5"

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Evropská ruleta")
        self.root.configure(bg=self.BG_DARK)
        self.root.geometry("1260x760")
        self.root.minsize(1160, 710)

        self.game = RouletteGame(balance=1000)
        self.selected_chip = 25
        self.spinning = False

        # Animační stav kola
        self.wheel_angle = 0.0
        self.ball_angle: Optional[float] = None
        self.ball_radius_ratio = 0.855
        self.anim_step = 0
        self.anim_total_steps = 220
        self.anim_start_wheel = 0.0
        self.anim_wheel_travel = 0.0
        self.anim_start_rel = 0.0
        self.anim_outcome: Optional[int] = None

        # Reference na prvky plátna a stojanu na žetony
        self.spot_boxes: Dict[BetKey, Tuple[float, float, float, float]] = {}
        self.spot_base_colors: Dict[BetKey, str] = {}
        self.hovered_spot: Optional[BetKey] = None
        self.chip_rack_boxes: Dict[int, Tuple[float, float, float]] = {}

        self._build_ui()
        self._draw_wheel()
        self._draw_table()
        self._draw_chip_rack()
        self._draw_history()
        self._refresh_status("Vyberte žeton dole a kliknutím na plátno umístěte sázku.")

    def _build_ui(self) -> None:
        # Horní lišta: přehledné karty zůstatku + historie padlých čísel + pravidla
        top_bar = tk.Frame(self.root, bg=self.BG_DARK, pady=10, padx=16)
        top_bar.pack(fill=tk.X)

        cards_frame = tk.Frame(top_bar, bg=self.BG_DARK)
        cards_frame.pack(side=tk.LEFT)

        self.lbl_balance = self._create_stat_card(cards_frame, "ZŮSTATEK", "1 000 Kč", self.GOLD_LIGHT)
        self.lbl_bet = self._create_stat_card(cards_frame, "VSAZENO", "0 Kč", self.TEXT_LIGHT)
        self.lbl_last_win = self._create_stat_card(cards_frame, "POSLEDNÍ VÝHRA", "0 Kč", "#86efac")

        # Historie čísel + tlačítko pravidel vpravo
        right_top = tk.Frame(top_bar, bg=self.BG_DARK)
        right_top.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(18, 0))

        self.btn_rules = tk.Button(
            right_top, text="? Výplaty", command=self._show_rules,
            font=("Segoe UI", 9, "bold"), bg="#123d29", fg=self.GOLD_LIGHT,
            activebackground="#1a573a", activeforeground=self.GOLD_LIGHT,
            relief=tk.FLAT, bd=0, padx=10, pady=6, cursor="hand2"
        )
        self.btn_rules.pack(side=tk.RIGHT, padx=(10, 0))

        hist_card = tk.Frame(
            right_top, bg=self.BG_CARD, highlightbackground="#1a5237",
            highlightthickness=1, padx=10, pady=4
        )
        hist_card.pack(side=tk.RIGHT, fill=tk.X, expand=True)

        tk.Label(
            hist_card, text="POSLEDNÍ ČÍSLA", font=("Segoe UI", 8, "bold"),
            fg=self.TEXT_MUTED, bg=self.BG_CARD
        ).pack(side=tk.LEFT, padx=(2, 10))

        self.history_canvas = tk.Canvas(
            hist_card, height=36, bg=self.BG_CARD, highlightthickness=0
        )
        self.history_canvas.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Zlatá oddělovací linka pod hlavičkou
        tk.Frame(self.root, bg="#6e5316", height=1).pack(fill=tk.X)

        # Hlavní herní stůl: vlevo kolo + výsledek, vpravo plátno + žetonový stojan + akce
        main_frame = tk.Frame(self.root, bg=self.BG_FELT, padx=16, pady=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Levý sloupec: kolo a výsledková karta
        left_col = tk.Frame(main_frame, bg=self.BG_FELT)
        left_col.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 16))

        self.wheel_size = 460
        self.wheel_canvas = tk.Canvas(
            left_col, width=self.wheel_size, height=self.wheel_size,
            bg=self.BG_FELT, highlightthickness=0
        )
        self.wheel_canvas.pack(pady=(4, 10))

        result_card = tk.Frame(
            left_col, bg=self.BG_CARD, highlightbackground="#6e5316",
            highlightthickness=1, padx=12, pady=8
        )
        result_card.pack(fill=tk.X, padx=12)

        self.result_orb = tk.Canvas(
            result_card, width=38, height=38, bg=self.BG_CARD, highlightthickness=0
        )
        self.result_orb.pack(side=tk.LEFT, padx=(0, 10))

        result_text_box = tk.Frame(result_card, bg=self.BG_CARD)
        result_text_box.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.lbl_result = tk.Label(
            result_text_box, text="Připraveno ke hře", font=("Segoe UI", 13, "bold"),
            fg=self.GOLD_LIGHT, bg=self.BG_CARD, anchor=tk.W
        )
        self.lbl_result.pack(fill=tk.X)

        self.lbl_result_sub = tk.Label(
            result_text_box, text="Vsaďte žetony na plátno a roztočte kolo",
            font=("Segoe UI", 9), fg=self.TEXT_MUTED, bg=self.BG_CARD, anchor=tk.W
        )
        self.lbl_result_sub.pack(fill=tk.X)
        self._draw_result_orb(None)

        # Pravý sloupec: sázecí plátno, stojan na žetony, ovládání
        right_col = tk.Frame(main_frame, bg=self.BG_FELT)
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.table_width = 736
        self.table_height = 382
        self.table_canvas = tk.Canvas(
            right_col, width=self.table_width, height=self.table_height,
            bg=self.BG_FELT, highlightthickness=0, cursor="hand2"
        )
        self.table_canvas.pack(pady=(4, 10))
        self.table_canvas.bind("<Button-1>", self._on_table_left_click)
        self.table_canvas.bind("<Button-3>", self._on_table_right_click)
        self.table_canvas.bind("<Motion>", self._on_table_motion)
        self.table_canvas.bind("<Leave>", self._on_table_leave)

        # Kreslený 3D stojan na žetony
        self.rack_width = 720
        self.rack_height = 84
        self.rack_canvas = tk.Canvas(
            right_col, width=self.rack_width, height=self.rack_height,
            bg=self.BG_FELT, highlightthickness=0, cursor="hand2"
        )
        self.rack_canvas.pack(pady=(0, 10))
        self.rack_canvas.bind("<Button-1>", self._on_rack_click)

        # Přehledná lišta akčních tlačítek
        ctrl_frame = tk.Frame(right_col, bg=self.BG_FELT, padx=8)
        ctrl_frame.pack(fill=tk.X, pady=(2, 0))

        btn_style = {
            "font": ("Segoe UI", 10, "bold"),
            "bg": "#12422c",
            "fg": self.TEXT_LIGHT,
            "activebackground": "#1a5c3d",
            "activeforeground": self.TEXT_LIGHT,
            "padx": 13,
            "pady": 9,
            "cursor": "hand2",
            "relief": tk.FLAT,
            "bd": 0,
            "highlightthickness": 1,
            "highlightbackground": "#256d4a",
        }

        self.btn_undo = tk.Button(ctrl_frame, text="↶ Zpět", command=self._undo_bet, **btn_style)
        self.btn_undo.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_clear = tk.Button(ctrl_frame, text="✕ Vymazat", command=self._clear_bets, **btn_style)
        self.btn_clear.pack(side=tk.LEFT, padx=6)

        self.btn_repeat = tk.Button(ctrl_frame, text="↻ Zopakovat", command=self._repeat_bets, **btn_style)
        self.btn_repeat.pack(side=tk.LEFT, padx=6)

        self.btn_double = tk.Button(ctrl_frame, text="2× Zdvojnásobit", command=self._double_bets, **btn_style)
        self.btn_double.pack(side=tk.LEFT, padx=6)

        self.btn_spin = tk.Button(
            ctrl_frame, text="ROZTOČIT KOLO", font=("Segoe UI", 12, "bold"),
            bg=self.GOLD, fg="#1a1204", activebackground=self.GOLD_LIGHT,
            activeforeground="#1a1204", padx=24, pady=9, cursor="hand2",
            relief=tk.FLAT, bd=0, highlightthickness=2,
            highlightbackground=self.GOLD_LIGHT, command=self._start_spin
        )
        self.btn_spin.pack(side=tk.RIGHT, padx=(10, 0))

        self.btn_topup = tk.Button(
            ctrl_frame, text="+1 000 Kč", command=self._top_up,
            font=("Segoe UI", 10, "bold"), bg="#1e40af", fg="white",
            activebackground="#2563eb", activeforeground="white",
            padx=12, pady=9, cursor="hand2", relief=tk.FLAT, bd=0,
            highlightthickness=1, highlightbackground="#3b82f6"
        )
        self.btn_topup.pack(side=tk.RIGHT, padx=(6, 0))

        # Spodní stavový řádek s nápovědou
        tk.Frame(self.root, bg="#13452d", height=1).pack(fill=tk.X, side=tk.BOTTOM)
        self.lbl_status = tk.Label(
            self.root, text="", font=("Segoe UI", 10),
            fg=self.TEXT_MUTED, bg=self.BG_DARK, anchor=tk.W, padx=16, pady=7
        )
        self.lbl_status.pack(fill=tk.X, side=tk.BOTTOM)

    def _create_stat_card(self, parent: tk.Frame, title: str, initial: str, value_color: str) -> tk.Label:
        outer = tk.Frame(
            parent, bg=self.BG_CARD, highlightbackground="#1a5237",
            highlightthickness=1, padx=12, pady=4
        )
        outer.pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(
            outer, text=title, font=("Segoe UI", 7, "bold"),
            fg=self.TEXT_MUTED, bg=self.BG_CARD, anchor=tk.W
        ).pack(fill=tk.X)
        lbl = tk.Label(
            outer, text=initial, font=("Segoe UI", 12, "bold"),
            fg=value_color, bg=self.BG_CARD, anchor=tk.W
        )
        lbl.pack(fill=tk.X)
        return lbl

    # --- Pomocné barvy pro stíny a odlesky ---
    @staticmethod
    def _pocket_shadow_hex(num: int) -> str:
        color = number_color(num)
        if color == "green":
            return "#0e4722"
        if color == "red":
            return "#741010"
        return "#0c0e13"

    @staticmethod
    def _spot_highlight_hex(fill_col: str) -> str:
        mapping = {
            "#19793b": "#239d4e",
            "#b91c1c": "#dc2626",
            "#161920": "#282e3b",
            "#114d31": "#186b44",
        }
        return mapping.get(fill_col, fill_col)

    @staticmethod
    def _spot_covered_glow_hex(fill_col: str) -> str:
        mapping = {
            "#19793b": "#218e47",
            "#b91c1c": "#cf2424",
            "#161920": "#232833",
            "#114d31": "#16623e",
        }
        return mapping.get(fill_col, fill_col)

    # --- Kreslení kola se stíny a detaily ---
    def _draw_wheel(self) -> None:
        c = self.wheel_canvas
        c.delete("all")
        size = self.wheel_size
        cx = cy = size / 2
        outer_r = size * 0.43

        self._draw_wheel_bowl(c, cx, cy, outer_r)
        self._draw_wheel_rotor(c, cx, cy, outer_r)
        self._draw_wheel_ball(c, cx, cy, outer_r)
        self._draw_wheel_turret(c, cx, cy, outer_r)

    def _draw_wheel_bowl(self, c: tk.Canvas, cx: float, cy: float, outer_r: float) -> None:
        # 6-vrstvý měkký vržený stín pod celým kolem směrem vpravo dolů
        shadow_layers = (
            (15, 18, 6, "#09321e"),
            (12, 15, 4, "#072818"),
            (9, 11, 2, "#062013"),
            (7, 8, 1, "#04180e"),
            (4, 5, 0, "#03110a"),
            (2, 3, 0, "#020b06"),
        )
        for dx, dy, expand, col in shadow_layers:
            r = outer_r + expand
            c.create_oval(cx - r + dx, cy - r + dy, cx + r + dx, cy + r + dy, fill=col, outline="")

        # Vnější mosazný lem + mahagonový korpus
        c.create_oval(
            cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
            fill="#281106", outline="#9c7322", width=3
        )
        wood_r = outer_r * 0.968
        c.create_oval(
            cx - wood_r, cy - wood_r, cx + wood_r, cy + wood_r,
            fill="#562813", outline="#38180a", width=2
        )
        # Konvexní světelný odlesk dřeva (horní-levý oblouk) a stínování (spodní-pravý oblouk)
        c.create_arc(
            cx - wood_r + 3, cy - wood_r + 3, cx + wood_r - 3, cy + wood_r - 3,
            start=70, extent=135, style=tk.ARC, outline="#8f4e29", width=5
        )
        c.create_arc(
            cx - wood_r + 5, cy - wood_r + 5, cx + wood_r - 5, cy + wood_r - 5,
            start=85, extent=100, style=tk.ARC, outline="#b2683a", width=2
        )
        c.create_arc(
            cx - wood_r + 3, cy - wood_r + 3, cx + wood_r - 3, cy + wood_r - 3,
            start=250, extent=135, style=tk.ARC, outline="#220d04", width=6
        )

        # Zlatá vnitřní obruba a kuličková dráha (konkávní stěna)
        rim_r = outer_r * 0.916
        c.create_oval(
            cx - rim_r, cy - rim_r, cx + rim_r, cy + rim_r,
            fill="#1a0b04", outline=self.GOLD, width=2.2
        )

        track_r = outer_r * 0.896
        c.create_oval(
            cx - track_r, cy - track_r, cx + track_r, cy + track_r,
            fill="#34180b", outline="#150803", width=2
        )
        # Konkávní osvětlení dráhy: stín vlevo nahoře pod okrajem, odlesk vpravo dole
        c.create_arc(
            cx - track_r + 3, cy - track_r + 3, cx + track_r - 3, cy + track_r - 3,
            start=65, extent=145, style=tk.ARC, outline="#180903", width=5
        )
        c.create_arc(
            cx - track_r + 3, cy - track_r + 3, cx + track_r - 3, cy + track_r - 3,
            start=245, extent=145, style=tk.ARC, outline="#5d2f18", width=3
        )

        # Hluboká prohlubeň mezi dráhou a rotorem (AO stín)
        well_r = outer_r * 0.812
        c.create_oval(
            cx - well_r, cy - well_r, cx + well_r, cy + well_r,
            fill="#0d0502", outline="#7c561a", width=1.6
        )

        # 8 diamantových mosazných deflektorů se směrovým stínem
        defl_r = outer_r * 0.855
        for i in range(8):
            ang = math.radians(i * 45 + 22.5)
            dx = cx + defl_r * math.sin(ang)
            dy = cy - defl_r * math.cos(ang)
            tang = ang + math.pi / 2
            ux, uy = math.sin(ang), -math.cos(ang)
            tx, ty = math.sin(tang), -math.cos(tang)

            # Vržený stín deflektoru vpravo dolů
            for sdx, sdy, scol in ((2.8, 3.2, "#190b05"), (1.6, 2.0, "#0b0402")):
                sx, sy = dx + sdx, dy + sdy
                c.create_polygon(
                    sx + 3.6 * ux, sy + 3.6 * uy,
                    sx + 6.4 * tx, sy + 6.4 * ty,
                    sx - 3.6 * ux, sy - 3.6 * uy,
                    sx - 6.4 * tx, sy - 6.4 * ty,
                    fill=scol, outline=""
                )

            c.create_polygon(
                dx + 3.6 * ux, dy + 3.6 * uy,
                dx + 6.4 * tx, dy + 6.4 * ty,
                dx - 3.6 * ux, dy - 3.6 * uy,
                dx - 6.4 * tx, dy - 6.4 * ty,
                fill=self.GOLD, outline="#744210", width=1
            )
            c.create_line(
                dx - 4.2 * tx, dy - 4.2 * ty, dx + 2.0 * ux, dy + 2.0 * uy,
                fill=self.GOLD_LIGHT, width=1.2
            )

    def _draw_wheel_rotor(self, c: tk.Canvas, cx: float, cy: float, outer_r: float) -> None:
        wheel_r = outer_r * 0.786
        pocket_outer_r = outer_r * 0.622
        pocket_inner_r = outer_r * 0.472
        seg_deg = 360.0 / len(WHEEL_ORDER)

        # Vržený stín rotoru do mísy
        c.create_oval(
            cx - wheel_r + 2.5, cy - wheel_r + 3.5, cx + wheel_r + 2.5, cy + wheel_r + 3.5,
            fill="#070301", outline=""
        )

        # 37 výsečí: vnější číselný pás + hlubší kapsy uvnitř
        for idx, num in enumerate(WHEEL_ORDER):
            center_deg = self.wheel_angle + idx * seg_deg
            tk_start = 90.0 - (center_deg + seg_deg / 2.0)

            c.create_arc(
                cx - wheel_r, cy - wheel_r, cx + wheel_r, cy + wheel_r,
                start=tk_start, extent=seg_deg,
                fill=number_color_hex(num), outline="#8d6d21", width=0.9
            )
            c.create_arc(
                cx - pocket_outer_r, cy - pocket_outer_r,
                cx + pocket_outer_r, cy + pocket_outer_r,
                start=tk_start, extent=seg_deg,
                fill=self._pocket_shadow_hex(num), outline="#5e4612", width=0.9
            )

        # Zvýraznění výherní kapsy po zastavení kola
        if not self.spinning and self.game.history:
            win_num = self.game.history[0]
            win_idx = WHEEL_ORDER.index(win_num)
            w_center = self.wheel_angle + win_idx * seg_deg
            w_start = 90.0 - (w_center + seg_deg / 2.0)
            c.create_arc(
                cx - wheel_r, cy - wheel_r, cx + wheel_r, cy + wheel_r,
                start=w_start, extent=seg_deg,
                fill="", outline=self.GOLD_LIGHT, width=2.6
            )

        # Oddělovací přepážky kapes (frets) se stíny + radiálně natočená čísla se stínem
        for idx, num in enumerate(WHEEL_ORDER):
            edge_deg = self.wheel_angle + (idx - 0.5) * seg_deg
            erad = math.radians(edge_deg)
            x_in = cx + pocket_inner_r * math.sin(erad)
            y_in = cy - pocket_inner_r * math.cos(erad)
            x_out = cx + pocket_outer_r * math.sin(erad)
            y_out = cy - pocket_outer_r * math.cos(erad)
            c.create_line(x_in + 1.3, y_in + 1.5, x_out + 1.3, y_out + 1.5, fill="#080503", width=2.2)
            c.create_line(x_in, y_in, x_out, y_out, fill="#e6ca7a", width=1.6)

            center_deg = self.wheel_angle + idx * seg_deg
            text_r = outer_r * 0.706
            rad = math.radians(center_deg)
            tx = cx + text_r * math.sin(rad)
            ty = cy - text_r * math.cos(rad)
            rot_angle = -center_deg
            c.create_text(
                tx + 1.0, ty + 1.1, text=str(num), fill="#060709",
                font=("Segoe UI", 9, "bold"), angle=rot_angle
            )
            c.create_text(
                tx, ty, text=str(num), fill="#f8fafc",
                font=("Segoe UI", 9, "bold"), angle=rot_angle
            )

        # Zlaté obruče rotoru + stín vnitřního prstence
        c.create_oval(
            cx - wheel_r, cy - wheel_r, cx + wheel_r, cy + wheel_r,
            fill="", outline=self.GOLD, width=2.2
        )
        c.create_oval(
            cx - pocket_outer_r, cy - pocket_outer_r,
            cx + pocket_outer_r, cy + pocket_outer_r,
            fill="", outline=self.GOLD, width=2
        )
        c.create_oval(
            cx - pocket_inner_r, cy - pocket_inner_r,
            cx + pocket_inner_r, cy + pocket_inner_r,
            fill="#140b06", outline=self.GOLD, width=2.2
        )

    def _draw_wheel_ball(self, c: tk.Canvas, cx: float, cy: float, outer_r: float) -> None:
        if self.ball_angle is None:
            return
        ball_r = outer_r * self.ball_radius_ratio
        brad = math.radians(self.ball_angle)
        bx = cx + ball_r * math.sin(brad)
        by = cy - ball_r * math.cos(brad)
        br = 7.3

        # Výškově závislý měkký stín kuličky
        height_factor = max(0.0, (self.ball_radius_ratio - 0.55) / 0.31)
        sh_dx = 2.0 + 4.2 * height_factor
        sh_dy = 2.5 + 4.8 * height_factor
        c.create_oval(
            bx - br + sh_dx - 1, by - br + sh_dy - 1,
            bx + br + sh_dx + 1, by + br + sh_dy + 1,
            fill="#170d07", outline=""
        )
        c.create_oval(
            bx - br + sh_dx, by - br + sh_dy, bx + br + sh_dx, by + br + sh_dy,
            fill="#070402", outline=""
        )

        # Vrstvená slonovinová kulička
        c.create_oval(
            bx - br, by - br, bx + br, by + br,
            fill="#94a3b8", outline="#475569", width=1
        )
        c.create_oval(
            bx - br + 0.8, by - br + 0.8, bx + br - 1.4, by + br - 1.4,
            fill="#e2e8f0", outline=""
        )
        c.create_oval(
            bx - br + 1.5, by - br + 1.2, bx + br - 2.6, by + br - 2.8,
            fill="#f8fafc", outline=""
        )
        c.create_oval(
            bx - br * 0.55, by - br * 0.62, bx - br * 0.05, by - br * 0.12,
            fill="#ffffff", outline=""
        )

    def _draw_wheel_turret(self, c: tk.Canvas, cx: float, cy: float, outer_r: float) -> None:
        hub_r = outer_r * 0.36
        # Vícevrstvý vržený stín věže
        for dx, dy, col in ((7, 9, "#110904"), (4, 6, "#090402")):
            c.create_oval(
                cx - hub_r + dx, cy - hub_r + dy, cx + hub_r + dx, cy + hub_r + dy,
                fill=col, outline=""
            )

        # Stupňovitý kužel
        c.create_oval(
            cx - hub_r, cy - hub_r, cx + hub_r, cy + hub_r,
            fill="#3e1f0e", outline=self.GOLD, width=2.5
        )
        cone_mid = hub_r * 0.78
        c.create_oval(
            cx - cone_mid, cy - cone_mid, cx + cone_mid, cy + cone_mid,
            fill="#7a5718", outline="#b58927", width=1.6
        )
        cone_top = hub_r * 0.54
        c.create_oval(
            cx - cone_top, cy - cone_top, cx + cone_top, cy + cone_top,
            fill="#be932a", outline=self.GOLD_LIGHT, width=1.5
        )
        c.create_arc(
            cx - hub_r * 0.82, cy - hub_r * 0.82,
            cx + hub_r * 0.82, cy + hub_r * 0.82,
            start=75, extent=125, style=tk.ARC, outline="#fae8a4", width=2.2
        )

        # 4 plastická ramena se stíny
        for i in range(4):
            ang = math.radians(self.wheel_angle + i * 90)
            ax = cx + (hub_r * 0.90) * math.sin(ang)
            ay = cy - (hub_r * 0.90) * math.cos(ang)
            c.create_line(cx + 2.5, cy + 3.5, ax + 2.5, ay + 3.5, fill="#160a04", width=5, capstyle=tk.ROUND)
            c.create_oval(ax - 2.5, ay - 1.5, ax + 7.2, ay + 8.2, fill="#160a04", outline="")
            c.create_line(cx, cy, ax, ay, fill="#c49a2a", width=3.8, capstyle=tk.ROUND)
            c.create_line(cx - 0.6, cy - 0.6, ax - 0.6, ay - 0.6, fill=self.GOLD_LIGHT, width=1.4, capstyle=tk.ROUND)
            c.create_oval(ax - 4.8, ay - 4.8, ax + 4.8, ay + 4.8, fill=self.GOLD, outline="#744210", width=1)
            c.create_oval(ax - 2.5, ay - 2.8, ax - 0.3, ay - 0.6, fill="#fffbeb", outline="")

        # Středová čepička
        cap_r = outer_r * 0.115
        c.create_oval(
            cx - cap_r + 2.5, cy - cap_r + 3.0, cx + cap_r + 2.5, cy + cap_r + 3.0,
            fill="#241306", outline=""
        )
        c.create_oval(
            cx - cap_r, cy - cap_r, cx + cap_r, cy + cap_r,
            fill=self.GOLD, outline="#744210", width=2
        )
        c.create_oval(
            cx - cap_r * 0.65, cy - cap_r * 0.65, cx + cap_r * 0.2, cy + cap_r * 0.2,
            fill=self.GOLD_LIGHT, outline=""
        )

        # Medailon posledního padlého čísla uprostřed stojícího kola
        if not self.spinning and self.game.history:
            last_num = self.game.history[0]
            badge_r = outer_r * 0.18
            for dx, dy, col in ((4, 5, "#190c04"), (2, 3, "#0d0602")):
                c.create_oval(
                    cx - badge_r + dx, cy - badge_r + dy,
                    cx + badge_r + dx, cy + badge_r + dy,
                    fill=col, outline=""
                )
            c.create_oval(
                cx - badge_r, cy - badge_r, cx + badge_r, cy + badge_r,
                fill=number_color_hex(last_num), outline=self.GOLD_LIGHT, width=2.5
            )
            c.create_arc(
                cx - badge_r + 3, cy - badge_r + 3, cx + badge_r - 3, cy + badge_r - 3,
                start=55, extent=130, style=tk.ARC, outline="#ffffff", width=1.3
            )
            c.create_text(cx + 1, cy + 1.2, text=str(last_num), fill="#060709", font=("Segoe UI", 14, "bold"))
            c.create_text(cx, cy, text=str(last_num), fill="white", font=("Segoe UI", 14, "bold"))

    # --- Kreslení sázecího plátna ---
    def _draw_table(self) -> None:
        c = self.table_canvas
        c.delete("all")
        self.spot_boxes.clear()
        self.spot_base_colors.clear()

        pad_x = 22
        pad_y = 20
        zero_w = 56
        cols = 12
        col_w = 48
        row_h = 64
        col_bet_w = 54
        doz_h = 52
        out_h = 54

        total_w = zero_w + cols * col_w + col_bet_w
        total_h = 3 * row_h + 8 + doz_h + 8 + out_h

        # Vícevrstvý měkký vržený stín pod dřevěným rámem stolu
        for dx, dy, pad, col in (
            (11, 13, 10, "#082e1c"),
            (8, 9, 9, "#062516"),
            (5, 6, 8, "#051d11"),
            (2, 3, 7, "#03120a"),
        ):
            c.create_rectangle(
                pad_x - pad + dx, pad_y - pad + dy,
                pad_x + total_w + pad + dx, pad_y + total_h + pad + dy,
                fill=col, outline=""
            )

        # Mahagonový rám + vnitřní zlatý okraj + zapuštěné sukno
        c.create_rectangle(
            pad_x - 8, pad_y - 8,
            pad_x + total_w + 8, pad_y + total_h + 8,
            fill="#3a1c0c", outline="#8c6219", width=2
        )
        c.create_line(
            pad_x - 7, pad_y - 7, pad_x + total_w + 7, pad_y - 7,
            fill="#70381b", width=2
        )
        c.create_line(
            pad_x - 7, pad_y - 7, pad_x - 7, pad_y + total_h + 7,
            fill="#70381b", width=2
        )
        c.create_rectangle(
            pad_x - 3, pad_y - 3,
            pad_x + total_w + 3, pad_y + total_h + 3,
            fill="#072718", outline=self.GOLD, width=1.6
        )

        # Zjisti pokrytá čísla při najetí myší na jakoukoli sázku
        hovered_covered = (
            covered_numbers(self.hovered_spot)
            if (self.hovered_spot is not None and not self.spinning)
            else frozenset()
        )

        # Nula (0)
        x0, y0 = pad_x, pad_y
        x1, y1 = x0 + zero_w, y0 + 3 * row_h
        self._register_spot(
            ("straight", 0), x0, y0, x1, y1, "#19793b", "0",
            font_size=17, is_covered_glow=(0 in hovered_covered)
        )

        # Čísla 1–36 (3 řady × 12 sloupců)
        grid_x0 = x1
        for col_idx in range(cols):
            for row_idx in range(3):
                num = col_idx * 3 + (3 - row_idx)
                rx0 = grid_x0 + col_idx * col_w
                ry0 = y0 + row_idx * row_h
                self._register_spot(
                    ("straight", num), rx0, ry0, rx0 + col_w, ry0 + row_h,
                    number_color_hex(num), str(num), font_size=14,
                    is_covered_glow=(num in hovered_covered)
                )

        # Řady 2:1 vpravo
        col_x0 = grid_x0 + cols * col_w
        for row_idx in range(3):
            target_col = 3 - row_idx
            ry0 = y0 + row_idx * row_h
            self._register_spot(
                ("column", target_col), col_x0, ry0, col_x0 + col_bet_w, ry0 + row_h,
                "#114d31", "2:1", font_size=12
            )

        # Tucty (1–12, 13–24, 25–36)
        doz_y0 = y0 + 3 * row_h + 8
        doz_w = 4 * col_w
        for idx, (dz_id, label) in enumerate([(1, "1. 12"), (2, "2. 12"), (3, "3. 12")]):
            dx0 = grid_x0 + idx * doz_w
            self._register_spot(
                ("dozen", dz_id), dx0, doz_y0, dx0 + doz_w, doz_y0 + doz_h,
                "#114d31", label, font_size=13
            )

        # Vnější rovné sázky
        out_y0 = doz_y0 + doz_h + 8
        out_w = 2 * col_w
        outside_defs = [
            ("low", "1–18", "#114d31"),
            ("even", "Sudá", "#114d31"),
            ("red", "Červená", "#b91c1c"),
            ("black", "Černá", "#161920"),
            ("odd", "Lichá", "#114d31"),
            ("high", "19–36", "#114d31"),
        ]
        for idx, (key_name, label, fill_col) in enumerate(outside_defs):
            ox0 = grid_x0 + idx * out_w
            self._register_spot(
                ("outside", key_name), ox0, out_y0, ox0 + out_w, out_y0 + out_h,
                fill_col, label, font_size=12
            )

        # Zlatá záře výherního čísla po skončení kola
        if self.game.history and not self.spinning:
            win_num = self.game.history[0]
            box = self.spot_boxes.get(("straight", win_num))
            if box:
                bx0, by0, bx1, by1 = box
                c.create_rectangle(
                    bx0 + 2, by0 + 2, bx1 - 2, by1 - 2,
                    outline="#b58918", width=5
                )
                c.create_rectangle(
                    bx0 + 3, by0 + 3, bx1 - 3, by1 - 3,
                    outline=self.GOLD_LIGHT, width=2.4
                )

        # 3D stohy žetonů na vsazených polích
        for bet_key, amount in self.game.bets.items():
            box = self.spot_boxes.get(bet_key)
            if not box or amount <= 0:
                continue
            bx0, by0, bx1, by1 = box
            cx = (bx0 + bx1) / 2
            cy = (by0 + by1) / 2 + (12 if bet_key[0] == "straight" else 10)
            self._draw_chip_stack(c, cx, cy, amount)

    def _draw_chip_stack(self, c: tk.Canvas, cx: float, cy: float, amount: int) -> None:
        chip_col = self._chip_color_for_amount(amount)
        r = 13.5
        layers = 3 if amount >= 200 else (2 if amount >= 50 else 1)

        # Měkký vržený stín na sukno
        for dx, dy, ex, col in ((3.5, 4.8, 1.5, "#062012"), (2.0, 3.0, 0.5, "#03120a")):
            c.create_oval(
                cx - r - ex + dx, cy - r - ex + dy,
                cx + r + ex + dx, cy + r + ex + dy,
                fill=col, outline=""
            )

        # Spodní vrstvy stohu
        for layer_idx in range(layers - 1, 0, -1):
            ly = cy + layer_idx * 2.6
            c.create_oval(
                cx - r, ly - r, cx + r, ly + r,
                fill="#111827", outline="#9ca3af", width=1.2
            )

        # Horní žeton s pruhy, vnitřním kroužkem a odleskem
        c.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill=chip_col, outline=self.GOLD_LIGHT, width=1.8
        )
        for i in range(6):
            ang = math.radians(i * 60 + 15)
            x_a = cx + (r - 2.6) * math.cos(ang)
            y_a = cy + (r - 2.6) * math.sin(ang)
            x_b = cx + (r - 0.5) * math.cos(ang)
            y_b = cy + (r - 0.5) * math.sin(ang)
            c.create_line(x_a, y_a, x_b, y_b, fill="#f8fafc", width=2)

        inner_r = r * 0.68
        c.create_oval(
            cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
            fill=chip_col, outline=self.GOLD_LIGHT, width=1
        )
        c.create_arc(
            cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2,
            start=45, extent=115, style=tk.ARC, outline="#ffffff", width=1.1
        )

        label = f"{amount}" if amount < 1000 else f"{amount // 1000}k"
        c.create_text(cx + 0.8, cy + 0.9, text=label, fill="#09090b", font=("Segoe UI", 8, "bold"))
        c.create_text(cx, cy, text=label, fill="white", font=("Segoe UI", 8, "bold"))

    def _register_spot(
        self,
        bet_key: BetKey,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        fill_col: str,
        label: str,
        font_size: int = 13,
        is_covered_glow: bool = False,
    ) -> None:
        self.spot_boxes[bet_key] = (x0, y0, x1, y1)
        self.spot_base_colors[bet_key] = fill_col
        c = self.table_canvas
        is_hovered = (not self.spinning) and (self.hovered_spot == bet_key)

        if is_hovered:
            actual_fill = self._spot_highlight_hex(fill_col)
        elif is_covered_glow:
            actual_fill = self._spot_covered_glow_hex(fill_col)
        else:
            actual_fill = fill_col

        c.create_rectangle(
            x0, y0, x1, y1,
            fill=actual_fill, outline="#c7a332", width=1.6
        )
        # Plastický vnitřní reliéf políčka
        bevel_light = self._spot_highlight_hex(actual_fill)
        c.create_line(x0 + 1.5, y0 + 1.5, x1 - 1.5, y0 + 1.5, fill=bevel_light, width=1.3)
        c.create_line(x0 + 1.5, y0 + 1.5, x0 + 1.5, y1 - 1.5, fill=bevel_light, width=1.3)
        c.create_line(x0 + 1.5, y1 - 1.5, x1 - 1.5, y1 - 1.5, fill="#071a10", width=1.4)
        c.create_line(x1 - 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, fill="#071a10", width=1.4)

        if is_hovered or is_covered_glow:
            c.create_rectangle(
                x0 + 2, y0 + 2, x1 - 2, y1 - 2,
                outline=self.GOLD_LIGHT if is_hovered else "#e9cf74",
                width=2 if is_hovered else 1.4
            )

        cx = (x0 + x1) / 2
        cy = (y0 + y1) / 2
        has_bet = self.game.bets.get(bet_key, 0) > 0

        # Kasinový kosočtverec pro červenou a černou sázku
        if bet_key[0] == "outside" and bet_key[1] in ("red", "black"):
            d_cy = cy - 10 if has_bet else cy
            c.create_polygon(
                cx + 1, d_cy - 17, cx + 30, d_cy + 1, cx + 1, d_cy + 19, cx - 28, d_cy + 1,
                fill="#07160e", outline=""
            )
            c.create_polygon(
                cx, d_cy - 18, cx + 29, d_cy, cx, d_cy + 18, cx - 29, d_cy,
                fill=actual_fill, outline=self.GOLD_LIGHT, width=1.4
            )

        if has_bet:
            cy -= 10
        c.create_text(
            cx + 1.2, cy + 1.4, text=label, fill="#040b07",
            font=("Segoe UI", font_size, "bold")
        )
        c.create_text(
            cx, cy, text=label, fill="white",
            font=("Segoe UI", font_size, "bold")
        )

    # --- Kreslení 3D stojanu na žetony ---
    def _draw_chip_rack(self) -> None:
        c = self.rack_canvas
        c.delete("all")
        self.chip_rack_boxes.clear()

        w, h = self.rack_width, self.rack_height
        # Vržený stín stojanu na sukno
        for dx, dy, col in ((6, 7, "#072818"), (3, 4, "#04160d")):
            c.create_rectangle(
                8 + dx, 6 + dy, w - 10 + dx, h - 8 + dy,
                fill=col, outline=""
            )

        # Mahagonovo-kožený podnos
        c.create_rectangle(
            8, 6, w - 10, h - 8,
            fill="#1f1108", outline="#8c6219", width=2
        )
        c.create_rectangle(
            12, 10, w - 14, h - 12,
            fill="#0b2c1c", outline="#1a5438", width=1.2
        )

        c.create_text(
            26, h / 2 - 8, text="ŽETONY", anchor=tk.W,
            fill=self.GOLD_LIGHT, font=("Segoe UI", 9, "bold")
        )
        c.create_text(
            26, h / 2 + 8, text="Vyberte hodnotu", anchor=tk.W,
            fill=self.TEXT_MUTED, font=("Segoe UI", 8)
        )

        start_x = 175
        spacing = 74
        base_cy = h / 2 - 1

        for idx, (val, chip_col, _) in enumerate(CHIP_VALUES):
            cx = start_x + idx * spacing
            is_selected = (val == self.selected_chip)
            r = 22
            cy = base_cy - (4 if is_selected else 0)
            self.chip_rack_boxes[val] = (cx, base_cy, r + 5)

            # Konkávní důlek ve stojanu
            c.create_oval(
                cx - r - 3, base_cy - r - 3, cx + r + 3, base_cy + r + 3,
                fill="#061910", outline="#164a31", width=1.2
            )

            # Vržený stín žetonu (hlubší když je vybraný/nadzdvižený)
            sh_dx, sh_dy = (4, 6) if is_selected else (2, 3)
            c.create_oval(
                cx - r + sh_dx, cy - r + sh_dy, cx + r + sh_dx, cy + r + sh_dy,
                fill="#030d08", outline=""
            )

            # Zlatá záře kolem aktivního žetonu
            if is_selected:
                c.create_oval(
                    cx - r - 3.5, cy - r - 3.5, cx + r + 3.5, cy + r + 3.5,
                    fill="", outline=self.GOLD_LIGHT, width=2.4
                )

            # Detailní 3D žeton
            c.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=chip_col, outline="#f8fafc" if is_selected else self.GOLD, width=2
            )
            for s in range(8):
                ang = math.radians(s * 45 + 22.5)
                x_a = cx + (r - 4.2) * math.cos(ang)
                y_a = cy + (r - 4.2) * math.sin(ang)
                x_b = cx + (r - 0.8) * math.cos(ang)
                y_b = cy + (r - 0.8) * math.sin(ang)
                c.create_line(x_a, y_a, x_b, y_b, fill="#f8fafc", width=2.8)

            inner_r = r * 0.64
            c.create_oval(
                cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
                fill=chip_col, outline=self.GOLD_LIGHT, width=1.4
            )
            c.create_arc(
                cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3,
                start=50, extent=115, style=tk.ARC, outline="#ffffff", width=1.4
            )
            c.create_text(cx + 1, cy + 1, text=str(val), fill="#09090b", font=("Segoe UI", 10, "bold"))
            c.create_text(cx, cy, text=str(val), fill="white", font=("Segoe UI", 10, "bold"))

        # Přehledná nápověda ovládání myší vpravo na stojanu
        c.create_text(
            w - 26, h / 2 - 9, text="Levý klik: vsadit žeton", anchor=tk.E,
            fill=self.TEXT_LIGHT, font=("Segoe UI", 9, "bold")
        )
        c.create_text(
            w - 26, h / 2 + 9, text="Pravý klik: odebrat celé pole", anchor=tk.E,
            fill=self.TEXT_MUTED, font=("Segoe UI", 8)
        )

    def _on_rack_click(self, event: tk.Event) -> None:
        if self.spinning:
            return
        for val, (cx, cy, hit_r) in self.chip_rack_boxes.items():
            if math.hypot(event.x - cx, event.y - cy) <= hit_r:
                self._select_chip(val)
                return

    @staticmethod
    def _chip_color_for_amount(amount: int) -> str:
        chosen = CHIP_VALUES[0][1]
        for val, col, _ in CHIP_VALUES:
            if amount >= val:
                chosen = col
        return chosen

    def _find_spot_at(self, x: float, y: float) -> Optional[BetKey]:
        for bet_key, (x0, y0, x1, y1) in self.spot_boxes.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return bet_key
        return None

    def _on_table_motion(self, event: tk.Event) -> None:
        if self.spinning:
            if self.hovered_spot is not None:
                self.hovered_spot = None
                self._draw_table()
            return
        spot = self._find_spot_at(event.x, event.y)
        if spot != self.hovered_spot:
            self.hovered_spot = spot
            self._draw_table()
            if spot is not None:
                ratio = bet_payout_ratio_text(spot)
                self._refresh_status(
                    f"{format_bet_label(spot)} • Výplata {ratio} • Levý klik: +{self.selected_chip} Kč"
                )
            else:
                self._refresh_status("Vyberte pole na plátně a kliknutím vsaďte.")

    def _on_table_leave(self, _event: tk.Event) -> None:
        if self.hovered_spot is not None:
            self.hovered_spot = None
            self._draw_table()

    # --- Interakce se sázkami ---
    def _select_chip(self, value: int) -> None:
        self.selected_chip = value
        self._draw_chip_rack()
        self._refresh_status(f"Vybrán žeton {value} Kč.")

    def _on_table_left_click(self, event: tk.Event) -> None:
        if self.spinning:
            return
        bet_key = self._find_spot_at(event.x, event.y)
        if not bet_key:
            return
        if self.game.place_bet(bet_key, self.selected_chip):
            self._draw_table()
            self._refresh_status(
                f"Vsazeno {self.selected_chip} Kč na: {format_bet_label(bet_key)}."
            )
        else:
            self._refresh_status(
                f"Nedostatek žetonů pro sázku {self.selected_chip} Kč! Vyberte menší žeton nebo dobijte."
            )

    def _on_table_right_click(self, event: tk.Event) -> None:
        if self.spinning:
            return
        bet_key = self._find_spot_at(event.x, event.y)
        if not bet_key:
            return
        removed = self.game.remove_bet_spot(bet_key)
        if removed > 0:
            self._draw_table()
            self._refresh_status(
                f"Odebrána sázka {removed} Kč z pole {format_bet_label(bet_key)}."
            )

    def _undo_bet(self) -> None:
        if self.spinning:
            return
        if self.game.undo_last_bet():
            self._draw_table()
            self._refresh_status("Poslední žeton vrácen.")

    def _clear_bets(self) -> None:
        if self.spinning:
            return
        refunded = self.game.clear_bets()
        self._draw_table()
        if refunded > 0:
            self._refresh_status(f"Všechny sázky vymazány (vráceno {refunded} Kč).")

    def _double_bets(self) -> None:
        if self.spinning:
            return
        if self.game.total_bet == 0:
            self._refresh_status("Nejprve položte alespoň jednu sázku.")
            return
        if self.game.double_bets():
            self._draw_table()
            self._refresh_status("Všechny sázky zdvojnásobeny.")
        else:
            self._refresh_status("Nedostatečný zůstatek pro zdvojnásobení sázky.")

    def _repeat_bets(self) -> None:
        if self.spinning:
            return
        if not self.game.last_bets:
            self._refresh_status("Zatím není žádná předchozí sázka k zopakování.")
            return
        if self.game.repeat_last_bets():
            self._draw_table()
            self._refresh_status("Předchozí sázky byly zopakovány.")
        else:
            self._refresh_status("Nedostatečný zůstatek pro zopakování minulých sázek.")

    def _top_up(self) -> None:
        if self.spinning:
            return
        self.game.balance += 1000
        self._refresh_status("Připsáno +1 000 Kč na váš účet.")

    def _show_rules(self) -> None:
        messagebox.showinfo(
            "Přehled výplat – Evropská ruleta",
            "• Přímá sázka na číslo (0–36): 35 : 1\n"
            "• Řada (2:1) nebo Dvanáctka (1. 12 / 2. 12 / 3. 12): 2 : 1\n"
            "• Rovné sázky (1–18, 19–36, Sudá, Lichá, Červená, Černá): 1 : 1\n\n"
            "Poznámka: Při padnutí nuly (0) vyhrávají pouze sázky na číslo 0."
        )

    # --- Roztočení a animace ---
    def _start_spin(self) -> None:
        if self.spinning:
            return
        if self.game.total_bet == 0:
            messagebox.showinfo("Žádná sázka", "Nejprve vsaďte alespoň jeden žeton na plátno.")
            return

        self.spinning = True
        self.hovered_spot = None
        self._set_controls_enabled(False)
        self._draw_table()

        outcome = self.game.draw_outcome()
        self.anim_outcome = outcome
        self.anim_step = 0
        self.anim_total_steps = 210

        self.anim_start_wheel = self.wheel_angle % 360.0
        self.anim_wheel_travel = 3 * 360.0 + self.game.rng.uniform(40.0, 320.0)
        self.anim_start_rel = 7 * 360.0 + self.game.rng.uniform(0.0, 360.0)
        self.ball_radius_ratio = 0.855

        self._draw_result_orb(None, spinning=True)
        self.lbl_result.configure(text="Kolo se točí...", fg=self.GOLD_LIGHT)
        self.lbl_result_sub.configure(text="Kulička je ve hře, hodně štěstí!")
        self._refresh_status("Hodně štěstí! Kulička je ve hře...")
        self._animate_step()

    def _animate_step(self) -> None:
        if not self.spinning or self.anim_outcome is None:
            return

        self.anim_step += 1
        t = min(1.0, self.anim_step / self.anim_total_steps)

        wheel_ease = 1.0 - (1.0 - t) ** 2.6
        self.wheel_angle = self.anim_start_wheel + self.anim_wheel_travel * wheel_ease

        target_idx = WHEEL_ORDER.index(self.anim_outcome)
        seg_deg = 360.0 / len(WHEEL_ORDER)
        pocket_world = self.wheel_angle + target_idx * seg_deg

        rel_remaining = (1.0 - t) ** 2.9
        rel_angle = self.anim_start_rel * rel_remaining
        self.ball_angle = pocket_world + rel_angle

        if t < 0.68:
            self.ball_radius_ratio = 0.855
        elif t < 0.84:
            drop_t = (t - 0.68) / 0.16
            self.ball_radius_ratio = 0.855 - 0.29 * (drop_t ** 1.4)
        elif t < 0.94:
            bounce_t = (t - 0.84) / 0.10
            self.ball_radius_ratio = 0.565 + 0.042 * math.sin(bounce_t * math.pi)
        else:
            self.ball_radius_ratio = 0.565

        self._draw_wheel()

        if t < 1.0:
            self.root.after(16, self._animate_step)
        else:
            self._finish_spin()

    def _finish_spin(self) -> None:
        outcome = self.anim_outcome
        assert outcome is not None
        staked = self.game.total_bet
        payout, net = self.game.resolve_spin(outcome)

        self.spinning = False
        self._set_controls_enabled(True)
        self._draw_wheel()
        self._draw_table()
        self._draw_history()
        self._draw_result_orb(outcome)

        color_cz = {"green": "Zelená", "red": "Červená", "black": "Černá"}[number_color(outcome)]
        payout_fmt = f"{payout:,} Kč".replace(",", " ")
        self.lbl_last_win.configure(text=payout_fmt)

        if payout > 0:
            self.lbl_result.configure(
                text=f"Výhra {payout_fmt}!", fg="#86efac"
            )
            self.lbl_result_sub.configure(
                text=f"Padlo číslo {outcome} ({color_cz}) • Čistý zisk {net:+} Kč"
            )
            msg = f"Gratulujeme! Padlo {outcome} ({color_cz}). Vyhráli jste {payout} Kč (čistý zisk {net:+} Kč)."
        else:
            self.lbl_result.configure(
                text=f"Padlo {outcome} ({color_cz})", fg="#fca5a5"
            )
            self.lbl_result_sub.configure(
                text=f"Bez výhry • Vsazeno bylo {staked} Kč"
            )
            msg = f"Padlo {outcome} ({color_cz}). Vsazeno bylo {staked} Kč."

        self._refresh_status(msg)

    def _set_controls_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        for btn in (
            self.btn_spin, self.btn_repeat, self.btn_double,
            self.btn_undo, self.btn_clear, self.btn_topup
        ):
            btn.configure(state=state)

    def _draw_result_orb(self, outcome: Optional[int], spinning: bool = False) -> None:
        c = self.result_orb
        c.delete("all")
        cx = cy = 19
        r = 15
        c.create_oval(cx - r + 2, cy - r + 3, cx + r + 2, cy + r + 3, fill="#04120b", outline="")
        if outcome is None:
            c.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill="#123d29", outline=self.GOLD if spinning else "#2c6b4b", width=2
            )
            c.create_text(
                cx, cy, text="•" if spinning else "?",
                fill=self.GOLD_LIGHT, font=("Segoe UI", 12, "bold")
            )
            return

        c.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill=number_color_hex(outcome), outline=self.GOLD_LIGHT, width=2
        )
        c.create_arc(
            cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2,
            start=50, extent=120, style=tk.ARC, outline="#ffffff", width=1.2
        )
        c.create_text(cx + 0.8, cy + 1, text=str(outcome), fill="#09090b", font=("Segoe UI", 11, "bold"))
        c.create_text(cx, cy, text=str(outcome), fill="white", font=("Segoe UI", 11, "bold"))

    def _draw_history(self) -> None:
        c = self.history_canvas
        c.delete("all")
        if not self.game.history:
            c.create_text(
                6, 18, text="Zatím neproběhlo žádné kolo", anchor=tk.W,
                fill="#6c947f", font=("Segoe UI", 9, "italic")
            )
            return

        x = 6
        for idx, num in enumerate(self.game.history):
            r = 13 if idx == 0 else 11.5
            cy = 18
            cx = x + r
            # Měkký stín korálku
            c.create_oval(
                cx - r + 1.5, cy - r + 2.5, cx + r + 1.5, cy + r + 2.5,
                fill="#04120b", outline=""
            )
            outline = self.GOLD_LIGHT if idx == 0 else "#4b6959"
            width = 2.2 if idx == 0 else 1.2
            c.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=number_color_hex(num), outline=outline, width=width
            )
            c.create_arc(
                cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2,
                start=50, extent=115, style=tk.ARC, outline="#ffffff", width=1
            )
            c.create_text(
                cx + 0.7, cy + 0.8, text=str(num), fill="#09090b",
                font=("Segoe UI", 9 if idx == 0 else 8, "bold")
            )
            c.create_text(
                cx, cy, text=str(num), fill="white",
                font=("Segoe UI", 9 if idx == 0 else 8, "bold")
            )
            x += 32 if idx == 0 else 28

    def _refresh_status(self, message: str) -> None:
        bal_str = f"{self.game.balance:,}".replace(",", " ")
        bet_str = f"{self.game.total_bet:,}".replace(",", " ")
        self.lbl_balance.configure(text=f"{bal_str} Kč")
        self.lbl_bet.configure(text=f"{bet_str} Kč")
        self.lbl_status.configure(text=message)


def main() -> None:
    root = tk.Tk()
    RouletteApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
