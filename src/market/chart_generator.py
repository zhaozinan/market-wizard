"""Candlestick chart renderer with Elliott Wave impulse and Fibonacci extension overlays."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import mplfinance as mpf
import pandas as pd

DEFAULT_CHARTS_DIR = Path(__file__).resolve().parent.parent.parent / "charts"


def render_elliott_chart(
    df: pd.DataFrame,
    analysis: dict[str, Any],
    interval: str = "1d",
    output_path: Optional[Path | str] = None,
) -> Path:
    """Render candlestick + volume chart with ZigZag, Elliott (0)-(5) labels, and Fib targets."""
    symbol = analysis["symbol"]
    end_date = analysis["end_date"]

    if output_path is None:
        DEFAULT_CHARTS_DIR.mkdir(parents=True, exist_ok=True)
        out_file = DEFAULT_CHARTS_DIR / f"{symbol}_elliott_{interval}_{end_date}.png"
    else:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)

    impulse = analysis.get("impulse")
    pivots = analysis.get("pivots", [])

    subtitle = "No valid 1-2-3-4-5 impulse detected (adjust threshold_pct)"
    if impulse:
        ext = f" | Extended: {impulse['extended_wave']}" if impulse.get("extended_wave") else ""
        subtitle = f"{impulse['direction'].upper()} {impulse['status'].replace('_', ' ')}{ext}"

    style = mpf.make_mpf_style(
        base_mpf_style="charles",
        gridstyle="--",
        gridcolor="#d9d9d9",
    )

    fig, axes = mpf.plot(
        df,
        type="candle",
        volume=True,
        style=style,
        title=f"{symbol} ({interval}) - Elliott Wave Study\n{subtitle}",
        ylabel="Price",
        ylabel_lower="Volume",
        figsize=(14, 8),
        returnfig=True,
    )

    ax = axes[0]
    price_span = float(df["High"].max() - df["Low"].min()) or 1.0
    label_offset = price_span * 0.03

    # Background ZigZag across all pivots
    if len(pivots) >= 2:
        zz_x = [p["index"] for p in pivots]
        zz_y = [p["price"] for p in pivots]
        ax.plot(zz_x, zz_y, color="#888888", linestyle=":", linewidth=1.2, alpha=0.8, label="ZigZag")

    # Highlighted Elliott Wave impulse + Fibonacci target lines
    if impulse:
        labels = impulse["labels"]
        wave_color = "#1565c0" if impulse["direction"] == "bullish" else "#c62828"
        imp_x = [item["index"] for item in labels]
        imp_y = [item["price"] for item in labels]
        ax.plot(imp_x, imp_y, color=wave_color, linewidth=2.4, marker="o", markersize=5, zorder=5, label="Impulse")

        for item in labels:
            idx = item["index"]
            price = item["price"]
            is_high = item["kind"] == "H"
            y_text = price + label_offset if is_high else price - label_offset
            va = "bottom" if is_high else "top"
            ax.annotate(
                f"({item['label']})\n{price:.2f}",
                xy=(idx, price),
                xytext=(idx, y_text),
                ha="center",
                va=va,
                fontsize=9,
                fontweight="bold",
                color=wave_color,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=wave_color, alpha=0.85),
                zorder=6,
            )

        # Plot key projected Fibonacci extension levels from the start of Wave 4 (or Wave 2)
        targets = impulse.get("projected_targets", {})
        fib_plot_keys = [
            ("w3_from_w2_1_618", "W3 1.618", "#ef6c00"),
            ("w5_from_w4_0_618_w1", "W5 0.618*W1", "#6a1b9a"),
            ("w5_from_w4_1_000_w1", "W5 1.000*W1", "#2e7d32"),
            ("w5_from_w4_1_618_w1", "W5 1.618*W1", "#00838f"),
        ]
        x_start = labels[-2]["index"] if len(labels) >= 2 else 0
        x_end = len(df) - 1

        for key, tag, color in fib_plot_keys:
            if key not in targets:
                continue
            level = targets[key]
            ax.hlines(level, xmin=x_start, xmax=x_end, colors=color, linestyles="--", linewidth=1.0, alpha=0.75)
            ax.text(
                x_end,
                level,
                f" {tag}: {level:.2f}",
                va="center",
                ha="left",
                fontsize=8,
                color=color,
                fontweight="bold",
            )

    ax.legend(loc="upper left", fontsize=8)
    fig.savefig(out_file, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_file
