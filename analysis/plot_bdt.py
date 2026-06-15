#!/usr/bin/env python3
"""
Plot battery drain test results from bdt_external.log.

Generates analysis/battery_drain_test_YYYY-MM-DD.png showing capacity %
and voltage over time for the main unplugged run, with USB-connected
pauses shaded.
"""

import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import matplotlib.ticker as ticker
except ImportError:
    print("ERROR: matplotlib not installed. Run: pip install matplotlib")
    sys.exit(1)

LOG_FILE = Path(__file__).parent.parent / "bdt_external.log"
OUTPUT_FILE = Path(__file__).parent / "battery_drain_test_2026-06-03.png"


def parse_time(hms: str, base_date: str = "2026-06-03") -> float:
    """Convert HH:MM:SS string to decimal hours since midnight."""
    dt = datetime.strptime(f"{base_date} {hms}", "%Y-%m-%d %H:%M:%S")
    return dt.hour + dt.minute / 60 + dt.second / 3600


def load_main_run(path: Path) -> tuple[list, list]:
    """
    Parse bdt_external.log, returning (data_rows, pause_bands).

    data_rows: list of dicts with keys time_h, capacity, voltage_mv, current_ma
    pause_bands: list of (start_h, end_h) for USB-connected intervals
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    # Find the last "# bdt_external started=" line — that is the main run.
    last_start_idx = -1
    for i, line in enumerate(lines):
        if line.startswith("# bdt_external started="):
            last_start_idx = i

    if last_start_idx == -1:
        print("ERROR: no 'bdt_external started' header found")
        sys.exit(1)

    data: list[dict] = []
    pauses: list[tuple[float, float]] = []
    pause_start: float | None = None

    row_re = re.compile(
        r"^(\d+)\t(\d{2}:\d{2}:\d{2})\t(\d+)\t(\d+)\t(-?\d+)\t(-?\d+)$"
    )
    pause_re  = re.compile(r"^# paused \(USB connected\) at .* (\d{2}:\d{2}:\d{2}) \d{4}$")
    resume_re = re.compile(r"^# resumed \(USB removed\) at .* (\d{2}:\d{2}:\d{2}) \d{4}$")

    for line in lines[last_start_idx:]:
        m = row_re.match(line)
        if m:
            _, ts, cap, volt, cur, _ = m.groups()
            data.append({
                "time_h":     parse_time(ts),
                "capacity":   int(cap),
                "voltage_mv": int(volt),
                "current_ma": int(cur),
            })
            continue

        m = pause_re.match(line)
        if m:
            pause_start = parse_time(m.group(1))
            continue

        m = resume_re.match(line)
        if m and pause_start is not None:
            pauses.append((pause_start, parse_time(m.group(1))))
            pause_start = None

    return data, pauses


def main() -> None:
    data, pauses = load_main_run(LOG_FILE)
    if not data:
        print("ERROR: no data rows parsed")
        sys.exit(1)

    times    = [d["time_h"]     for d in data]
    capacity = [d["capacity"]   for d in data]
    voltage  = [d["voltage_mv"] for d in data]
    current  = [abs(d["current_ma"]) for d in data]  # discharge is negative in sysfs

    duration_h  = times[-1] - times[0]
    cap_drop    = capacity[0] - capacity[-1]
    volt_drop   = voltage[0] - voltage[-1]
    avg_current = sum(current) / len(current) if current else 0
    n_cycles    = len(data)

    fig, ax1 = plt.subplots(figsize=(13, 6))
    fig.patch.set_facecolor("#f8f9fa")
    ax1.set_facecolor("#f8f9fa")

    # USB pause shading
    for ps, pe in pauses:
        ax1.axvspan(ps, pe, color="#ffcccc", alpha=0.6, zorder=1, label="_nolegend_")

    # Battery capacity (left axis)
    color_cap = "#1f77b4"
    ax1.step(times, capacity, where="post", color=color_cap, linewidth=2,
             label="Battery %", zorder=3)
    ax1.set_xlabel("Time of day (hours)", fontsize=12)
    ax1.set_ylabel("Battery capacity (%)", color=color_cap, fontsize=12)
    ax1.tick_params(axis="y", labelcolor=color_cap)
    ax1.set_ylim(min(capacity) - 3, max(capacity) + 3)
    ax1.xaxis.set_major_formatter(ticker.FuncFormatter(
        lambda x, _: f"{int(x):02d}:{int((x % 1) * 60):02d}"
    ))
    ax1.grid(axis="x", linestyle="--", alpha=0.4, zorder=0)
    ax1.grid(axis="y", linestyle=":", alpha=0.3, zorder=0)

    # Voltage (right axis)
    ax2 = ax1.twinx()
    color_volt = "#d62728"
    ax2.plot(times, voltage, color=color_volt, linewidth=1.4, alpha=0.85,
             label="Voltage (mV)", zorder=2)
    ax2.set_ylabel("Voltage (mV)", color=color_volt, fontsize=12)
    ax2.tick_params(axis="y", labelcolor=color_volt)
    ax2.set_ylim(min(voltage) - 30, max(voltage) + 30)

    # Title
    ax1.set_title(
        "Nook Glowlight 4 Plus — Battery Drain Test (2026-06-03)\n"
        "Unplugged, KOReader deep sleep + RTC wakeup, 1 page/min",
        fontsize=13, fontweight="bold", pad=12,
    )

    # Stats box
    stats = (
        f"Duration:       {duration_h:.1f} h\n"
        f"Page turns:    {n_cycles}\n"
        f"Battery drop:  {capacity[0]}% → {capacity[-1]}%  (−{cap_drop}%)\n"
        f"Drain rate:     {cap_drop / duration_h:.2f} %/hr\n"
        f"Voltage drop:  {voltage[0]} → {voltage[-1]} mV  (−{volt_drop} mV)\n"
        f"Avg current:   ~{avg_current:.0f} mA (discharge)"
    )
    ax1.text(
        0.012, 0.03, stats,
        transform=ax1.transAxes,
        fontsize=9.5,
        verticalalignment="bottom",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.85, edgecolor="#cccccc"),
        family="monospace",
        zorder=5,
    )

    # Legend
    cap_patch  = mpatches.Patch(color=color_cap,  label="Battery %")
    volt_patch = mpatches.Patch(color=color_volt, label="Voltage (mV)")
    usb_patch  = mpatches.Patch(color="#ffcccc",  alpha=0.6, label="USB connected (test paused)")
    ax1.legend(handles=[cap_patch, volt_patch, usb_patch],
               loc="upper right", fontsize=10, framealpha=0.9)

    plt.tight_layout()
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_FILE, dpi=150, bbox_inches="tight")
    print(f"SUCCESS: chart saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
