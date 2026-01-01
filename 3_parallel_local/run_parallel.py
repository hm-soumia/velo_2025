import argparse
from pathlib import Path
import multiprocessing as mp
import pandas as pd
import matplotlib.pyplot as plt

from model import State, run_simulation

def _mp_worker(worker_id, tasks, result_queue):
    """Run a subset of simulations and push per-run results to a multiprocessing Queue."""
    for run in tasks:
        run_id = run["run_id"]
        metrics = run_simulation(
            initial_mailly=int(run["init_mailly"]),
            initial_moulin=int(run["init_moulin"]),
            steps=int(run["steps"]),
            p1=float(run["p1"]),
            p2=float(run["p2"]),
            seed=int(run["seed"]),
        )

        result_queue.put(
            {
                "run_id": run_id,
                "steps": int(run["steps"]),
                "p1": float(run["p1"]),
                "p2": float(run["p2"]),
                "init_mailly": int(run["init_mailly"]),
                "init_moulin": int(run["init_moulin"]),
                "seed": int(run["seed"]),
                "final_mailly": metrics["mailly"][-1],
                "final_moulin": metrics["moulin"][-1],
                "final_unmet_mailly": metrics["unmet_mailly"][-1],
                "final_unmet_moulin": metrics["unmet_moulin"][-1],
                "final_imbalance": metrics["final_imbalance"][-1],
            }
        )

def parse_args():
    """Parse command line arguments for parallel parameter sweep.

    Returns:
        Parsed arguments containing:
        - params: Path to CSV file with parameter combinations
        - out_dir: Output directory for results
        - workers: Number of worker processes ('auto' for automatic detection)
        - plot: Boolean flag to generate plots after run

    Note:
        Use argparse.ArgumentParser to define all required and optional arguments
    """
    # TODO: Implement argument parsing
   # pass
        # TODO: Implement argument parsing
    parser = argparse.ArgumentParser(
        description="Run parallel parameter sweep using multiprocessing for bike-sharing simulation"
    )

    parser.add_argument(
        "--params",
        type=str,
        required=True,
        help="Path to CSV file with parameter combinations",
    )
    parser.add_argument(
        "--out_dir",
        type=str,
        default="results/multiprocessing_sweep",
        help="Output directory for results",
    )
    parser.add_argument(
        "--workers",
        type=str,
        default="auto",
        help="Number of worker processes ('auto' for automatic detection)",
    )
    parser.add_argument(
        "--plot",
        action="store_true",
        help="Generate plots after run",
    )

    return parser.parse_args()



def main():
    """Main function to run parallel parameter sweep using multiprocessing.

    This function should:
    1. Parse command line arguments
    2. Read parameter combinations from CSV file
    3. Set up parallel processing with appropriate number of workers
    4. Submit simulation jobs to worker processes
    5. Collect results as they complete
    6. Aggregate and save results
    7. Optionally generate plots

    Expected parameter CSV columns:
    - steps: Number of simulation steps
    - p1: Probability Mailly->Moulin
    - p2: Probability Moulin->Mailly
    - init_mailly: Initial bikes at Mailly
    - init_moulin: Initial bikes at Moulin
    - seed: Random seed

    Output files:
    - metrics.csv: Aggregated metrics for all runs
    - Optional plots: PNG files for timeseries and metrics visualization

    Note:
        - Use multiprocessing for parallel processing
    """
    # TODO: Implement parallel parameter sweep workflow
   # pass
    import os
    import time

    args = parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    params_df = pd.read_csv(args.params)

    required_columns = ["steps", "p1", "p2", "init_mailly", "init_moulin", "seed"]
    for col in required_columns:
        if col not in params_df.columns:
            raise ValueError(f"Missing required column: {col}")

    n_runs = len(params_df)
    if n_runs == 0:
        (out_dir / "metrics.csv").write_text("", encoding="utf-8")
        return

    # ---- Sequential baseline (for speedup measurement) ----
    t0 = time.perf_counter()
    for _, row in params_df.iterrows():
        _ = run_simulation(
            initial_mailly=int(row["init_mailly"]),
            initial_moulin=int(row["init_moulin"]),
            steps=int(row["steps"]),
            p1=float(row["p1"]),
            p2=float(row["p2"]),
            seed=int(row["seed"]),
        )
    seq_time = time.perf_counter() - t0

    # ---- Decide number of worker processes ----
    if str(args.workers).lower() == "auto":
        workers = os.cpu_count() or 1
    else:
        workers = int(args.workers)
        if workers < 1:
            workers = 1
    workers = min(workers, n_runs)

    # ---- Divide the simulation work by parameter sets (chunks) ----
    tasks = []
    for run_id, (_, row) in enumerate(params_df.iterrows()):
        tasks.append(
            {
                "run_id": run_id,
                "steps": row["steps"],
                "p1": row["p1"],
                "p2": row["p2"],
                "init_mailly": row["init_mailly"],
                "init_moulin": row["init_moulin"],
                "seed": row["seed"],
            }
        )

    chunk = (n_runs + workers - 1) // workers
    chunks = [tasks[i : i + chunk] for i in range(0, n_runs, chunk)]

    # ---- Run multiprocessing jobs and collect results via Queue ----
    result_queue = mp.Queue()
    procs = []

    t1 = time.perf_counter()
    for wid, sub_tasks in enumerate(chunks):
        p = mp.Process(target=_mp_worker, args=(wid, sub_tasks, result_queue))
        p.start()
        procs.append(p)

    results = []
    for _ in range(n_runs):
        results.append(result_queue.get())

    for p in procs:
        p.join()
    par_time = time.perf_counter() - t1

    # ---- Save aggregated metrics ----
    results_df = pd.DataFrame(results).sort_values("run_id").reset_index(drop=True)
    metrics_file = out_dir / "metrics.csv"
    results_df.to_csv(metrics_file, index=False)

    # ---- Measure and document speedup + notes on limits/bottlenecks ----
    speedup = (seq_time / par_time) if par_time > 0 else float("inf")
    perf_text = (
        f"Sequential time (s): {seq_time:.6f}\n"
        f"Multiprocessing time (s): {par_time:.6f}\n"
        f"Processes used: {workers}\n"
        f"Speedup: {speedup:.3f}x\n"
        "Notes:\n"
        "- Speedup may be limited by process start-up overhead and inter-process communication (Queue).\n"
        "- If each simulation is short, overhead can dominate and reduce gains.\n"
        "- CPU, memory bandwidth, and OS scheduling can also become bottlenecks.\n"
    )
    print(perf_text)
    (out_dir / "performance.txt").write_text(perf_text, encoding="utf-8")

    # ---- Optional plots (timeseries sample + metrics + timing comparison) ----
    if args.plot and not results_df.empty:
        # Timing comparison bar chart
        fig = plt.figure(figsize=(6, 4))
        labels = ["Sequential", "Multiprocessing"]
        values = [seq_time, par_time]
        plt.bar(labels, values)
        plt.ylabel("Time (seconds)")
        plt.title("Runtime comparison")
        plt.grid(True, axis="y", alpha=0.3)
        for i, v in enumerate(values):
            plt.text(i, v, f"{v:.4f}s", ha="center", va="bottom")
        fig.tight_layout()
        fig.savefig(out_dir / "timing_comparison.png", dpi=150)
        plt.close(fig)

        # Aggregated metrics visualization
        fig, axes = plt.subplots(1, 3, figsize=(15, 4))

        axes[0].scatter(results_df["p1"], results_df["final_mailly"], alpha=0.7)
        axes[0].set_xlabel("Probability Mailly->Moulin (p1)")
        axes[0].set_ylabel("Final bikes at Mailly")
        axes[0].set_title("Final Mailly vs p1")
        axes[0].grid(True, alpha=0.3)

        axes[1].scatter(results_df["p2"], results_df["final_moulin"], alpha=0.7)
        axes[1].set_xlabel("Probability Moulin->Mailly (p2)")
        axes[1].set_ylabel("Final bikes at Moulin")
        axes[1].set_title("Final Moulin vs p2")
        axes[1].grid(True, alpha=0.3)

        axes[2].hist(results_df["final_imbalance"], bins=15)
        axes[2].set_xlabel("Final imbalance (mailly - moulin)")
        axes[2].set_ylabel("Runs")
        axes[2].set_title("Final imbalance distribution")
        axes[2].grid(True, alpha=0.3)

        fig.tight_layout()
        fig.savefig(out_dir / "metrics_plots.png", dpi=150)
        plt.close(fig)

        plt.show()



if __name__ == "__main__":
    main()
