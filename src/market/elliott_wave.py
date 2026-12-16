"""
Elliott Wave Impulse (1-2-3-4-5) detector and Fibonacci extension/retracement analyzer.

Elliott Wave Primer (Motive / Impulse Phase):
- Markets move in 5-wave impulses in the direction of the primary trend (Waves 1, 3, 5)
  separated by two counter-trend pullbacks (Waves 2 and 4):
    Bullish: 0(L) -> 1(H) -> 2(L) -> 3(H) -> 4(L) -> 5(H)
    Bearish: 0(H) -> 1(L) -> 2(H) -> 3(L) -> 4(H) -> 5(L)
- Three unbreakable ("cardinal") rules separate a valid impulse from random noise:
    1. Wave 2 never retraces 100% or more of Wave 1 (cannot break past Wave 0).
    2. Wave 3 is never the shortest of the three motive waves (Waves 1, 3, 5).
    3. Wave 4 never overlaps Wave 1's price territory (in a bullish impulse, W4 low > W1 high).
- Fibonacci ratios are guidelines (not hard rules) used to measure pullbacks (retracements)
  and project trend targets (extensions).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal, Optional

import pandas as pd

# Standard Fibonacci retracement ratios (used for corrective pullbacks: W2/W1, W4/W3)
FIB_RETRACEMENTS = (0.236, 0.382, 0.500, 0.618, 0.786, 0.886)

# Standard Fibonacci extension ratios (used for motive projections: W3/W1, W5/W1, W5/W0-3)
FIB_EXTENSIONS = (0.618, 1.000, 1.272, 1.618, 2.000, 2.618, 3.618, 4.236)


@dataclass(frozen=True)
class Pivot:
    """One confirmed swing turning point on the price chart."""

    index: int          # Bar position in the DataFrame (0..N-1), used as X-axis on charts
    date: str           # YYYY-MM-DD of the turning point
    price: float        # Bar High (if kind == "H") or Bar Low (if kind == "L")
    kind: Literal["H", "L"]  # "H" = swing high (peak), "L" = swing low (trough)


def _nearest_fib(ratio: float, levels: tuple[float, ...]) -> dict[str, float]:
    """Compare an observed wave ratio against standard Fibonacci levels and report deviation."""
    nearest = min(levels, key=lambda lvl: abs(lvl - ratio))
    return {
        "actual": round(ratio, 4),
        "nearest_fib": nearest,
        "deviation": round(ratio - nearest, 4),  # Close to 0 means a tight Fibonacci fit
    }


def detect_zigzag_pivots(df: pd.DataFrame, threshold_pct: float = 5.0) -> list[Pivot]:
    """
    Step 1: Filter out minor price noise and extract alternating swing highs ('H') and lows ('L').

    How ZigZag works:
    - A swing high is only confirmed once price drops by at least `threshold_pct`% from that peak.
    - A swing low is only confirmed once price rallies by at least `threshold_pct`% from that trough.
    - Smaller `threshold_pct` (e.g. 2-3%) finds shorter-term sub-waves; larger (e.g. 8-12%) finds
      higher-degree macro waves.
    """
    if df.empty or len(df) < 3:
        return []

    threshold = threshold_pct / 100.0
    highs = df["High"].to_numpy(dtype=float)
    lows = df["Low"].to_numpy(dtype=float)
    dates = [pd.Timestamp(ts).strftime("%Y-%m-%d") for ts in df.index]

    pivots: list[Pivot] = []
    trend: Optional[Literal["up", "down"]] = None  # Current active leg direction
    extreme_idx = 0
    extreme_high = highs[0]
    extreme_low = lows[0]
    high_idx = 0
    low_idx = 0

    for i in range(1, len(df)):
        h = highs[i]
        l = lows[i]

        if trend is None:
            # Initialization phase: wait until price moves >= threshold_pct from either the
            # running low (starts an uptrend) or running high (starts a downtrend).
            if h > extreme_high:
                extreme_high = h
                high_idx = i
            if l < extreme_low:
                extreme_low = l
                low_idx = i

            up_move = (h - extreme_low) / extreme_low if extreme_low > 0 else 0.0
            down_move = (extreme_high - l) / extreme_high if extreme_high > 0 else 0.0

            if up_move >= threshold and up_move >= down_move:
                pivots.append(Pivot(low_idx, dates[low_idx], round(float(extreme_low), 4), "L"))
                trend = "up"
                extreme_idx = i
                extreme_high = h
            elif down_move >= threshold:
                pivots.append(Pivot(high_idx, dates[high_idx], round(float(extreme_high), 4), "H"))
                trend = "down"
                extreme_idx = i
                extreme_low = l
        elif trend == "up":
            # In an upward leg: keep extending the peak, or lock it in once price pulls back >= threshold.
            if h >= extreme_high:
                extreme_high = h
                extreme_idx = i
            elif extreme_high > 0 and (extreme_high - l) / extreme_high >= threshold:
                pivots.append(Pivot(extreme_idx, dates[extreme_idx], round(float(extreme_high), 4), "H"))
                trend = "down"
                extreme_idx = i
                extreme_low = l
        else:  # trend == "down"
            # In a downward leg: keep extending the trough, or lock it in once price bounces >= threshold.
            if l <= extreme_low:
                extreme_low = l
                extreme_idx = i
            elif extreme_low > 0 and (h - extreme_low) / extreme_low >= threshold:
                pivots.append(Pivot(extreme_idx, dates[extreme_idx], round(float(extreme_low), 4), "L"))
                trend = "up"
                extreme_idx = i
                extreme_high = h

    # Append the latest unconfirmed extreme so an in-progress wave (e.g. forming Wave 5) is visible.
    if trend == "up":
        if not pivots or pivots[-1].index != extreme_idx:
            pivots.append(Pivot(extreme_idx, dates[extreme_idx], round(float(extreme_high), 4), "H"))
    elif trend == "down":
        if not pivots or pivots[-1].index != extreme_idx:
            pivots.append(Pivot(extreme_idx, dates[extreme_idx], round(float(extreme_low), 4), "L"))

    return pivots


def _evaluate_five_wave_impulse(seq: list[Pivot]) -> Optional[dict[str, Any]]:
    """
    Step 2a: Test whether 6 consecutive pivots [0, 1, 2, 3, 4, 5] form a valid 5-wave impulse.
    Returns None if any cardinal Elliott rule is violated.
    """
    # Check alternating High/Low pattern to determine bullish vs bearish direction
    kinds = [p.kind for p in seq]
    if kinds == ["L", "H", "L", "H", "L", "H"]:
        direction: Literal["bullish", "bearish"] = "bullish"
        sign = 1.0  # Motive waves push UP (+), targets project above p2/p4
    elif kinds == ["H", "L", "H", "L", "H", "L"]:
        direction = "bearish"
        sign = -1.0  # Motive waves push DOWN (-), targets project below p2/p4
    else:
        return None

    # Price levels at each wave endpoint (0 = impulse origin, 1..5 = end of Waves 1..5)
    p0, p1, p2, p3, p4, p5 = [p.price for p in seq]

    # Absolute price distance covered by each individual wave
    w1 = abs(p1 - p0)
    w2 = abs(p2 - p1)
    w3 = abs(p3 - p2)
    w4 = abs(p4 - p3)
    w5 = abs(p5 - p4)
    w0_to_3 = abs(p3 - p0)  # Combined net distance from Wave 0 to end of Wave 3 (used for W5 Fib)

    if w1 <= 0 or w3 <= 0:
        return None

    # --- Cardinal Elliott Wave Impulse Rules ---
    if direction == "bullish":
        rule_w2_no_full_retrace = p2 > p0  # Rule 1: Wave 2 low must stay above Wave 0 origin
        rule_w3_breaks_w1 = p3 > p1        # Wave 3 must make a new high beyond Wave 1
        rule_w4_no_overlap_w1 = p4 > p1    # Rule 3: Wave 4 low must not dip into Wave 1 territory
        w5_truncated = p5 <= p3            # Guideline note: W5 failing to beat W3 = "truncation"
    else:
        rule_w2_no_full_retrace = p2 < p0  # Rule 1: Wave 2 high must stay below Wave 0 origin
        rule_w3_breaks_w1 = p3 < p1        # Wave 3 must make a new low below Wave 1
        rule_w4_no_overlap_w1 = p4 < p1    # Rule 3: Wave 4 high must not rise into Wave 1 territory
        w5_truncated = p5 >= p3            # Truncation in a bearish impulse

    # Rule 2: Wave 3 cannot be shorter than BOTH Wave 1 and Wave 5
    rule_w3_not_shortest = not (w3 < w1 and w3 < w5)

    all_rules_valid = (
        rule_w2_no_full_retrace
        and rule_w3_breaks_w1
        and rule_w3_not_shortest
        and rule_w4_no_overlap_w1
    )
    if not all_rules_valid:
        return None

    # --- Wave Extension Check ---
    # In most impulses, exactly one motive wave (usually W3 in stocks, sometimes W5 in commodities)
    # stretches far beyond the others (>= 1.618x the second-longest motive wave).
    motive = {"W1": w1, "W3": w3, "W5": w5}
    sorted_motive = sorted(motive.items(), key=lambda kv: kv[1], reverse=True)
    largest_name, largest_len = sorted_motive[0]
    second_len = sorted_motive[1][1]
    extended_wave = largest_name if second_len > 0 and (largest_len / second_len) >= 1.618 else None

    # --- Fibonacci Guidelines Check ---
    # Typical textbook relationships:
    # - W2 retraces 50% or 61.8% of W1
    # - W3 extends to 1.618x (or 2.618x) of W1
    # - W4 is usually shallower, retracing 23.6% or 38.2% of W3
    # - W5 often equals W1 (1.000x), 0.618x of W1, or 0.618x of the net W0->W3 move
    fib_checks = {
        "w2_retracement_of_w1": _nearest_fib(w2 / w1, FIB_RETRACEMENTS),
        "w3_extension_of_w1": _nearest_fib(w3 / w1, FIB_EXTENSIONS),
        "w4_retracement_of_w3": _nearest_fib(w4 / w3, FIB_RETRACEMENTS),
        "w5_vs_w1": _nearest_fib(w5 / w1, FIB_EXTENSIONS),
        "w5_vs_w0_to_w3": _nearest_fib(w5 / w0_to_3, FIB_EXTENSIONS) if w0_to_3 > 0 else None,
    }

    # Price levels where textbook Fibonacci extensions project Wave 3 (from p2) and Wave 5 (from p4)
    projected_targets = {
        "w3_from_w2_1_618": round(p2 + sign * 1.618 * w1, 4),
        "w3_from_w2_2_618": round(p2 + sign * 2.618 * w1, 4),
        "w5_from_w4_0_618_w1": round(p4 + sign * 0.618 * w1, 4),
        "w5_from_w4_1_000_w1": round(p4 + sign * 1.000 * w1, 4),
        "w5_from_w4_1_618_w1": round(p4 + sign * 1.618 * w1, 4),
        "w5_from_w4_0_618_w0_3": round(p4 + sign * 0.618 * w0_to_3, 4),
    }

    return {
        "status": "complete_5_wave",
        "direction": direction,
        "labels": [
            {"label": str(idx), **asdict(pivot)} for idx, pivot in enumerate(seq)
        ],
        "wave_lengths": {
            "W1": round(w1, 4),
            "W2": round(w2, 4),
            "W3": round(w3, 4),
            "W4": round(w4, 4),
            "W5": round(w5, 4),
        },
        "rules": {
            "w2_no_full_retrace": rule_w2_no_full_retrace,
            "w3_breaks_w1": rule_w3_breaks_w1,
            "w3_not_shortest": rule_w3_not_shortest,
            "w4_no_overlap_w1": rule_w4_no_overlap_w1,
            "w5_truncated": w5_truncated,
            "all_cardinal_rules_passed": True,
        },
        "extended_wave": extended_wave,
        "fibonacci_checks": fib_checks,
        "projected_targets": projected_targets,
    }


def _evaluate_developing_impulse(seq: list[Pivot]) -> Optional[dict[str, Any]]:
    """
    Step 2b (Fallback): Test a 5-pivot sequence [0, 1, 2, 3, 4] when Wave 5 has not completed yet.
    Useful in live trading to project where Wave 5 may terminate from the Wave 4 pivot.
    """
    kinds = [p.kind for p in seq]
    if kinds == ["L", "H", "L", "H", "L"]:
        direction: Literal["bullish", "bearish"] = "bullish"
        sign = 1.0
    elif kinds == ["H", "L", "H", "L", "H"]:
        direction = "bearish"
        sign = -1.0
    else:
        return None

    p0, p1, p2, p3, p4 = [p.price for p in seq]
    w1, w2, w3, w4 = abs(p1 - p0), abs(p2 - p1), abs(p3 - p2), abs(p4 - p3)
    w0_to_3 = abs(p3 - p0)
    if w1 <= 0 or w3 <= 0:
        return None

    # Validate rules 1 & 3 (Wave 2 doesn't break Wave 0; Wave 3 breaks Wave 1; Wave 4 doesn't overlap Wave 1)
    if direction == "bullish":
        valid = (p2 > p0) and (p3 > p1) and (p4 > p1)
    else:
        valid = (p2 < p0) and (p3 < p1) and (p4 < p1)

    if not valid:
        return None

    return {
        "status": "developing_wave_5",
        "direction": direction,
        "labels": [{"label": str(idx), **asdict(pivot)} for idx, pivot in enumerate(seq)],
        "wave_lengths": {
            "W1": round(w1, 4),
            "W2": round(w2, 4),
            "W3": round(w3, 4),
            "W4": round(w4, 4),
        },
        "rules": {
            "w2_no_full_retrace": True,
            "w3_breaks_w1": True,
            "w4_no_overlap_w1": True,
            "all_cardinal_rules_passed": True,
        },
        "extended_wave": "W3" if (w3 / w1) >= 1.618 else None,
        "fibonacci_checks": {
            "w2_retracement_of_w1": _nearest_fib(w2 / w1, FIB_RETRACEMENTS),
            "w3_extension_of_w1": _nearest_fib(w3 / w1, FIB_EXTENSIONS),
            "w4_retracement_of_w3": _nearest_fib(w4 / w3, FIB_RETRACEMENTS),
        },
        # Projected Wave 5 target zones measured forward from Wave 4's endpoint (p4)
        "projected_targets": {
            "w5_from_w4_0_618_w1": round(p4 + sign * 0.618 * w1, 4),
            "w5_from_w4_1_000_w1": round(p4 + sign * 1.000 * w1, 4),
            "w5_from_w4_1_618_w1": round(p4 + sign * 1.618 * w1, 4),
            "w5_from_w4_0_618_w0_3": round(p4 + sign * 0.618 * w0_to_3, 4),
        },
    }


def analyze_elliott_impulse(
    df: pd.DataFrame,
    symbol: str,
    threshold_pct: float = 5.0,
) -> dict[str, Any]:
    """
    Main entrypoint:
    1. Extract ZigZag swing pivots from OHLCV bars.
    2. Walk backward from the most recent pivot to find the latest valid 0-1-2-3-4-5 impulse.
    3. If no complete 5-wave impulse exists, look for a developing 0-1-2-3-4 setup awaiting Wave 5.
    """
    pivots = detect_zigzag_pivots(df, threshold_pct=threshold_pct)
    latest_close = round(float(df["Close"].iloc[-1]), 4)
    latest_date = pd.Timestamp(df.index[-1]).strftime("%Y-%m-%d")

    best_impulse: Optional[dict[str, Any]] = None

    # Scan right-to-left (most recent first) for a complete 6-pivot (0-1-2-3-4-5) impulse
    for end in range(len(pivots), 5, -1):
        candidate = _evaluate_five_wave_impulse(pivots[end - 6 : end])
        if candidate is not None:
            best_impulse = candidate
            break

    # If none found, scan right-to-left for a developing 5-pivot (0-1-2-3-4) setup awaiting Wave 5
    if best_impulse is None and len(pivots) >= 5:
        for end in range(len(pivots), 4, -1):
            candidate = _evaluate_developing_impulse(pivots[end - 5 : end])
            if candidate is not None:
                best_impulse = candidate
                break

    return {
        "symbol": symbol.upper(),
        "bars_analyzed": len(df),
        "start_date": pd.Timestamp(df.index[0]).strftime("%Y-%m-%d"),
        "end_date": latest_date,
        "latest_close": latest_close,
        "zigzag_threshold_pct": threshold_pct,
        "total_pivots": len(pivots),
        "pivots": [asdict(p) for p in pivots],
        "impulse": best_impulse,
    }
