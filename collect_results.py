"""Collects the Datapoints results into results/results.csv for the graphs.

For each in<i>.txt it records the problem size (len(x) + len(y)) and the time and
memory from the basic and efficient output files. It also warns if the two
algorithms gave different costs. Run ./run_all.sh first (it calls this at the end).
"""
import csv
import os

from basic import read_input

DATA_DIR = "Datapoints"
RESULTS_DIR = "results"


def read_output(path):
    """return (cost, time_ms, memory_kb) from an output file"""
    with open(path) as file:
        lines = [line.strip() for line in file]
    return int(lines[0]), float(lines[3]), float(lines[4])


def main():
    rows = []
    for i in range(1, 16):
        x, y = read_input(os.path.join(DATA_DIR, f"in{i}.txt"))
        b_cost, b_time, b_mem = read_output(os.path.join(RESULTS_DIR, f"basic_out{i}.txt"))
        e_cost, e_time, e_mem = read_output(os.path.join(RESULTS_DIR, f"efficient_out{i}.txt"))
        if b_cost != e_cost:
            print(f"WARNING in{i}: basic cost {b_cost} != efficient cost {e_cost}")
        rows.append([f"in{i}", len(x) + len(y), b_time, e_time, b_mem, e_mem])

    rows.sort(key=lambda row: row[1])  # sort by problem size for plotting
    out_path = os.path.join(RESULTS_DIR, "results.csv")
    with open(out_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["file", "problem_size", "basic_time_ms", "efficient_time_ms",
                         "basic_memory_kb", "efficient_memory_kb"])
        writer.writerows(rows)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
