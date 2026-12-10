from pathlib import Path
import re

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd

# configuration

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
PLOT_DIR = PROJECT_ROOT / "plot"

NUM_TESTS = 15

PLOT_DIR.mkdir(parents=True, exist_ok=True)

# plot styling

plt.style.use("seaborn-v0_8-whitegrid")

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 12,
    "axes.titlesize": 18,
    "axes.titleweight": "bold",
    "axes.labelsize": 13,
    "axes.labelweight": "medium",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#CBD5E1",
    "axes.labelcolor": "#334155",
    "xtick.color": "#475569",
    "ytick.color": "#475569",
    "legend.fontsize": 11,
    "legend.frameon": False,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 300,
})

BASIC_COLOR = "#2563EB"
EFFICIENT_COLOR = "#EA580C"

# output file parsing

def extract_number(text):
    """get numeric value from output line"""

    match = re.search(
        r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?",
        text.replace(",", "")
    )

    if match is None:
        raise ValueError(f"No numerical value found: {text}")

    return float(match.group())

def parse_output(file_path):
    """read cost, aligned strings, runtime and memory from output file"""

    with open(file_path, "r") as file:
        lines = [
            line.strip()
            for line in file
            if line.strip()
        ]

    if len(lines) < 5:
        raise ValueError(
            f"Invalid output format in {file_path.name}"
        )

    # extract alignment cost
    cost = extract_number(lines[0])

    # identify aligned DNA strings
    aligned_strings = []

    for line in lines:
        candidate = line.split(":", 1)[-1].strip()

        if re.fullmatch(r"[ACGT_-]+", candidate):
            aligned_strings.append(candidate)

    if len(aligned_strings) != 2:
        raise ValueError(
            f"Could not identify two aligned strings "
            f"in {file_path.name}"
        )

    aligned_string1, aligned_string2 = aligned_strings

    # verify that the aligned strings have equal lengths
    if len(aligned_string1) != len(aligned_string2):
        raise ValueError(
            f"Aligned strings have different lengths "
            f"in {file_path.name}"
        )

    # normalize gap characters
    aligned_string1 = aligned_string1.replace("-", "_")
    aligned_string2 = aligned_string2.replace("-", "_")

    # check for invalid double-gap columns
    if any(
        a == "_" and b == "_"
        for a, b in zip(aligned_string1, aligned_string2)
    ):
        raise ValueError(
            f"Double-gap column detected in {file_path.name}"
        )

    # remove gaps to get m and n
    string1 = aligned_string1.replace("_", "")
    string2 = aligned_string2.replace("_", "")

    m = len(string1)
    n = len(string2)

    # find labeled time and memory lines, if present
    time_line = next(
        (
            line for line in lines
            if line.lower().startswith("time taken:")
        ),
        None
    )

    memory_line = next(
        (
            line for line in lines
            if line.lower().startswith("memory used:")
        ),
        None
    )

    # fall back to the last two lines for standard output
    time_ms = extract_number(
        time_line if time_line is not None else lines[-2]
    )

    memory_kb = extract_number(
        memory_line if memory_line is not None else lines[-1]
    )

    return {
        "cost": cost,
        "m": m,
        "n": n,
        "string1": string1,
        "string2": string2,
        "problem_size": m + n,
        "time_ms": time_ms,
        "memory_kb": memory_kb,
    }

# collect benchmark results

if not RESULTS_DIR.is_dir():
    raise FileNotFoundError(
        f"Results directory not found: {RESULTS_DIR}"
    )

records = []

print("=" * 75)
print("READING SEQUENCE ALIGNMENT BENCHMARK RESULTS")
print("=" * 75)

print(f"\nResults directory: {RESULTS_DIR}\n")

for i in range(1, NUM_TESTS + 1):

    basic_path = RESULTS_DIR / f"basic_out{i}.txt"
    efficient_path = RESULTS_DIR / f"efficient_out{i}.txt"

    # check that both output files exist
    if not basic_path.exists():
        print(f"WARNING: Missing {basic_path.name}")
        continue

    if not efficient_path.exists():
        print(f"WARNING: Missing {efficient_path.name}")
        continue

    basic = parse_output(basic_path)
    efficient = parse_output(efficient_path)

    # check that both alignments recover the same input strings
    if (
        basic["string1"] != efficient["string1"]
        or basic["string2"] != efficient["string2"]
    ):
        raise ValueError(
            f"Input strings do not match for test {i}"
        )

    # check whether both algorithms report the same cost
    cost_match = basic["cost"] == efficient["cost"]

    if not cost_match:
        print(
            f"WARNING: Alignment costs differ for test {i}"
        )

    records.append({
        "Test": i,
        "m": basic["m"],
        "n": basic["n"],
        "Problem Size": basic["problem_size"],
        "Basic Cost": basic["cost"],
        "Efficient Cost": efficient["cost"],
        "Cost Match": cost_match,
        "Basic Time (ms)": basic["time_ms"],
        "Efficient Time (ms)": efficient["time_ms"],
        "Basic Memory (KB)": basic["memory_kb"],
        "Efficient Memory (KB)": efficient["memory_kb"],
    })

    status = "PASS" if cost_match else "FAIL"

    print(
        f"Test {i:2d} | "
        f"Size: {basic['problem_size']:6,d} | "
        f"Basic: {basic['time_ms']:10.2f} ms | "
        f"Efficient: {efficient['time_ms']:10.2f} ms | "
        f"Cost: {status}"
    )

if not records:
    raise RuntimeError(
        f"No valid result pairs found in {RESULTS_DIR}"
    )

# organize results

df = pd.DataFrame(records)

# sort by actual problem size rather than filename
df = df.sort_values(
    ["Problem Size", "Test"]
).reset_index(drop=True)

# compute comparison metrics

# percentage of memory saved by the efficient algorithm
df["Memory Savings (%)"] = (
    1 - df["Efficient Memory (KB)"]
    / df["Basic Memory (KB)"].replace(0, float("nan"))
) * 100

# efficient runtime divided by basic runtime
df["Runtime Ratio"] = (
    df["Efficient Time (ms)"]
    / df["Basic Time (ms)"].replace(0, float("nan"))
)

# basic memory divided by efficient memory
df["Memory Reduction Ratio"] = (
    df["Basic Memory (KB)"]
    / df["Efficient Memory (KB)"].replace(0, float("nan"))
)

# percentage runtime overhead
df["Runtime Overhead (%)"] = (
    df["Runtime Ratio"] - 1
) * 100

# export data tables

df.to_csv(
    PLOT_DIR / "plot_data.csv",
    index=False,
    float_format="%.4f"
)

report_columns = [
    "Test",
    "Problem Size",
    "Basic Time (ms)",
    "Efficient Time (ms)",
    "Basic Memory (KB)",
    "Efficient Memory (KB)",
    "Memory Savings (%)",
    "Runtime Ratio",
]

with open(
    PLOT_DIR / "plot_data_table.md",
    "w"
) as file:

    file.write(
        "# Sequence Alignment Benchmark Results\n\n"
    )

    file.write(
        df[report_columns].to_markdown(
            index=False,
            floatfmt=".2f"
        )
    )

    file.write("\n")

# reusable comparison plot function

def create_comparison_plot(
    basic_column,
    efficient_column,
    title,
    ylabel,
    filename,
    log_scale=False
):
    """plot basic and efficient results on the same axes"""

    fig, ax = plt.subplots(
        figsize=(11, 6.5),
        layout="constrained"
    )

    x = df["Problem Size"]

    ax.plot(
        x,
        df[basic_column],
        color=BASIC_COLOR,
        label="Basic Algorithm",
        linewidth=2.5,
        linestyle="-",
        marker="o",
        markersize=7,
        markeredgecolor="white",
        markeredgewidth=0.8,
        zorder=3
    )

    ax.plot(
        x,
        df[efficient_column],
        color=EFFICIENT_COLOR,
        label="Memory-Efficient Algorithm",
        linewidth=2.5,
        linestyle="--",
        marker="s",
        markersize=7,
        markeredgecolor="white",
        markeredgewidth=0.8,
        zorder=3
    )

    ax.set_title(
        title,
        loc="left",
        pad=20
    )

    ax.set_xlabel(
        "Problem Size (m + n)",
        labelpad=12
    )

    ax.set_ylabel(
        ylabel,
        labelpad=12
    )

    ax.legend(
        loc="upper left",
        borderaxespad=1
    )

    ax.xaxis.set_major_formatter(
        ticker.StrMethodFormatter("{x:,.0f}")
    )

    ax.xaxis.set_major_locator(
        ticker.MaxNLocator(8, integer=True)
    )

    ax.grid(
        True,
        axis="y",
        linestyle="--",
        alpha=0.7
    )

    ax.grid(False, axis="x")
    ax.set_axisbelow(True)
    ax.margins(x=0.04)

    if log_scale:

        if (
            (df[basic_column] <= 0).any()
            or (df[efficient_column] <= 0).any()
        ):
            print(
                f"Skipping {filename}: "
                "log scale requires positive values."
            )

            plt.close(fig)
            return

        ax.set_yscale("log")

    else:

        ax.set_ylim(bottom=0)

        ax.yaxis.set_major_formatter(
            ticker.FuncFormatter(
                lambda value, position: f"{value:,.4g}"
                if abs(value) < 1
                else f"{value:,.1f}".rstrip("0").rstrip(".")
            )
        )

    fig.savefig(
        PLOT_DIR / f"{filename}.png",
        bbox_inches="tight",
        dpi=300
    )

    fig.savefig(
        PLOT_DIR / f"{filename}.pdf",
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Generated: {filename}.png and .pdf")

# graph 1: cpu time vs. problem size

print("\n" + "=" * 75)
print("GENERATING GRAPHS")
print("=" * 75 + "\n")

create_comparison_plot(
    basic_column="Basic Time (ms)",
    efficient_column="Efficient Time (ms)",
    title="CPU Time vs. Problem Size",
    ylabel="CPU Time (ms)",
    filename="cpu_time_vs_problem_size"
)

# graph 2: memory usage vs. problem size

create_comparison_plot(
    basic_column="Basic Memory (KB)",
    efficient_column="Efficient Memory (KB)",
    title="Memory Usage vs. Problem Size",
    ylabel="Memory Usage (KB)",
    filename="memory_usage_vs_problem_size"
)

# graph 3: cpu time (logarithmic scale)

create_comparison_plot(
    basic_column="Basic Time (ms)",
    efficient_column="Efficient Time (ms)",
    title="CPU Time vs. Problem Size (Log Scale)",
    ylabel="CPU Time (ms)",
    filename="cpu_time_log_scale",
    log_scale=True
)

# graph 4: memory usage (logarithmic scale)

create_comparison_plot(
    basic_column="Basic Memory (KB)",
    efficient_column="Efficient Memory (KB)",
    title="Memory Usage vs. Problem Size (Log Scale)",
    ylabel="Memory Usage (KB)",
    filename="memory_usage_log_scale",
    log_scale=True
)

# graph 5: memory savings

fig, ax = plt.subplots(
    figsize=(11, 6.5),
    layout="constrained"
)

ax.plot(
    df["Problem Size"],
    df["Memory Savings (%)"],
    color="#059669",
    linewidth=2.5,
    marker="o",
    markersize=7,
    markeredgecolor="white",
    markeredgewidth=0.8,
    label="Memory Savings",
    zorder=3
)

ax.axhline(
    y=0,
    color="#64748B",
    linestyle="--",
    linewidth=1
)

ax.set_title(
    "Memory Savings of the Efficient Algorithm",
    loc="left",
    pad=20
)

ax.set_xlabel("Problem Size (m + n)", labelpad=12)
ax.set_ylabel("Memory Savings (%)", labelpad=12)

ax.xaxis.set_major_formatter(
    ticker.StrMethodFormatter("{x:,.0f}")
)

ax.xaxis.set_major_locator(
    ticker.MaxNLocator(8, integer=True)
)

ax.yaxis.set_major_formatter(
    ticker.PercentFormatter(xmax=100)
)

ax.grid(True, axis="y", linestyle="--", alpha=0.7)
ax.grid(False, axis="x")
ax.set_axisbelow(True)

fig.savefig(
    PLOT_DIR / "memory_savings.png",
    bbox_inches="tight",
    dpi=300
)

fig.savefig(
    PLOT_DIR / "memory_savings.pdf",
    bbox_inches="tight"
)

plt.close(fig)

print("Generated: memory_savings.png and .pdf")

# graph 6: runtime ratio

fig, ax = plt.subplots(
    figsize=(11, 6.5),
    layout="constrained"
)

ax.plot(
    df["Problem Size"],
    df["Runtime Ratio"],
    color="#7C3AED",
    linewidth=2.5,
    marker="D",
    markersize=7,
    markeredgecolor="white",
    markeredgewidth=0.8,
    label="Efficient / Basic Runtime",
    zorder=3
)

# ratio of 1 means equal runtime
ax.axhline(
    y=1,
    color="#64748B",
    linestyle="--",
    linewidth=1.5,
    label="Equal Runtime"
)

ax.set_title(
    "Runtime Ratio of the Efficient Algorithm",
    loc="left",
    pad=20
)

ax.set_xlabel("Problem Size (m + n)", labelpad=12)
ax.set_ylabel("Efficient Runtime / Basic Runtime", labelpad=12)

ax.xaxis.set_major_formatter(
    ticker.StrMethodFormatter("{x:,.0f}")
)

ax.xaxis.set_major_locator(
    ticker.MaxNLocator(8, integer=True)
)

ax.yaxis.set_major_formatter(
    ticker.StrMethodFormatter("{x:.2f}x")
)

ax.set_ylim(bottom=0)

ax.legend(loc="upper left")
ax.grid(True, axis="y", linestyle="--", alpha=0.7)
ax.grid(False, axis="x")
ax.set_axisbelow(True)

fig.savefig(
    PLOT_DIR / "runtime_ratio.png",
    bbox_inches="tight",
    dpi=300
)

fig.savefig(
    PLOT_DIR / "runtime_ratio.pdf",
    bbox_inches="tight"
)

plt.close(fig)

print("Generated: runtime_ratio.png and .pdf")

# print and export benchmark summary

largest = df.iloc[-1]

summary = f"""
===========================================================================
BENCHMARK SUMMARY
===========================================================================

CORRECTNESS
-----------
Test pairs processed: {len(df)}/{NUM_TESTS}
Matching alignment costs: {df['Cost Match'].sum()}/{len(df)}
Mismatched alignment costs: {(~df['Cost Match']).sum()}

PROBLEM SIZES
-------------
Smallest problem size: {df['Problem Size'].min():,.0f}
Largest problem size:  {df['Problem Size'].max():,.0f}

LARGEST TEST CASE
-----------------
Test number: {largest['Test']}
String 1 length (m): {largest['m']:,.0f}
String 2 length (n): {largest['n']:,.0f}
Total problem size:  {largest['Problem Size']:,.0f}

Basic runtime:     {largest['Basic Time (ms)']:,.2f} ms
Efficient runtime: {largest['Efficient Time (ms)']:,.2f} ms

Basic memory:     {largest['Basic Memory (KB)']:,.2f} KB
Efficient memory: {largest['Efficient Memory (KB)']:,.2f} KB

Memory savings:          {largest['Memory Savings (%)']:.2f}%
Memory reduction factor: {largest['Memory Reduction Ratio']:.2f}x
Runtime ratio:           {largest['Runtime Ratio']:.2f}x
Runtime overhead:        {largest['Runtime Overhead (%)']:.2f}%

OVERALL STATISTICS
------------------
Average basic runtime:     {df['Basic Time (ms)'].mean():,.2f} ms
Average efficient runtime: {df['Efficient Time (ms)'].mean():,.2f} ms

Average basic memory:     {df['Basic Memory (KB)'].mean():,.2f} KB
Average efficient memory: {df['Efficient Memory (KB)'].mean():,.2f} KB

Average memory savings: {df['Memory Savings (%)'].mean():.2f}%
Maximum memory savings: {df['Memory Savings (%)'].max():.2f}%
Average runtime ratio:  {df['Runtime Ratio'].mean():.2f}x

OUTPUT DIRECTORY
----------------
{PLOT_DIR}

===========================================================================
"""

print(summary)

with open(
    PLOT_DIR / "benchmark_summary.txt",
    "w"
) as file:
    file.write(summary)

print("All graphs, data tables, and summary statistics saved successfully.")