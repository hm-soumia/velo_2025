import argparse
from pathlib import Path
import threading
import pandas as pd
import matplotlib.pyplot as plt


from model import State, run_simulation



def _thread_worker(job_queue, results, timeseries_by_run, lock, plot_enabled, global_stats):
    """Worker that consumes jobs from a Queue and appends results."""
    import queue  


    while True:
        try:
            run_id, params = job_queue.get_nowait()
        except queue.Empty:
            return


        metrics = run_simulation(
            initial_mailly=int(params["init_mailly"]),
            initial_moulin=int(params["init_moulin"]),
            steps=int(params["steps"]),
            p1=float(params["p1"]),
            p2=float(params["p2"]),
            seed=int(params["seed"]),
        )


        result = {
            "run_id": run_id,
            "steps": int(params["steps"]),
            "p1": float(params["p1"]),
            "p2": float(params["p2"]),
            "init_mailly": int(params["init_mailly"]),
            "init_moulin": int(params["init_moulin"]),
            "seed": int(params["seed"]),
            "final_mailly": metrics["mailly"][-1],
            "final_moulin": metrics["moulin"][-1],
            "final_unmet_mailly": metrics["unmet_mailly"][-1],
            "final_unmet_moulin": metrics["unmet_moulin"][-1],
            "final_imbalance": metrics["final_imbalance"][-1],
        }


        with lock:
            results.append(result)

            # a Lock for global statistics 
            global_stats["total_runs"] += 1
            global_stats["total_unmet_mailly"] += int(result["final_unmet_mailly"])
            global_stats["total_unmet_moulin"] += int(result["final_unmet_moulin"])

            if plot_enabled and run_id < 4:
                timeseries_by_run[run_id] = metrics


        job_queue.task_done()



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
        # TODO: Implement argument parsing
    parser = argparse.ArgumentParser(
        description="Run parallel parameter sweep using threading for bike-sharing simulation"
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
        default="results/parallel_sweep",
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
    """Main function to run parallel parameter sweep using threading.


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
        - Use the threading module for parallel processing
    """
    import time  
    import queue


    args = parse_args()


    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)


    params_df = pd.read_csv(args.params)


    required_columns = ["steps", "p1", "p2", "init_mailly", "init_moulin", "seed"]
    for col in required_columns:
        if col not in params_df.columns:
            raise ValueError(f"Missing required column: {col}")


    n_runs = len(params_df)


    # ----------------------------
    # 1) Sequential baseline timing
    # ----------------------------
    t0 = time.perf_counter()
    seq_results = []
    seq_timeseries = {}  # store a few runs for optional plotting


    for run_id, (_, row) in enumerate(params_df.iterrows()):
        metrics = run_simulation(
            initial_mailly=int(row["init_mailly"]),
            initial_moulin=int(row["init_moulin"]),
            steps=int(row["steps"]),
            p1=float(row["p1"]),
            p2=float(row["p2"]),
            seed=int(row["seed"]),
        )


        seq_results.append(
            {
                "run_id": run_id,
                "steps": int(row["steps"]),
                "p1": float(row["p1"]),
                "p2": float(row["p2"]),
                "init_mailly": int(row["init_mailly"]),
                "init_moulin": int(row["init_moulin"]),
                "seed": int(row["seed"]),
                "final_mailly": metrics["mailly"][-1],
                "final_moulin": metrics["moulin"][-1],
                "final_unmet_mailly": metrics["unmet_mailly"][-1],
                "final_unmet_moulin": metrics["unmet_moulin"][-1],
                "final_imbalance": metrics["final_imbalance"][-1],
            }
        )


        if args.plot and run_id < 4:
            seq_timeseries[run_id] = metrics


    seq_time = time.perf_counter() - t0


    
    # Parallel run with EXACTLY 4 threads
    
    if args.workers == "auto":
        n_threads = 4
    else:
        n_threads = int(args.workers)


    lock = threading.Lock()


    # Global stats protected by the Lock 
    global_stats = {
        "total_runs": 0,
        "total_unmet_mailly": 0,
        "total_unmet_moulin": 0,
    }


    par_results = []
    par_timeseries = {}


    job_queue = queue.Queue()
    for run_id, (_, row) in enumerate(params_df.iterrows()):
        job_queue.put(
            (
                run_id,
                {
                    "steps": int(row["steps"]),
                    "p1": float(row["p1"]),
                    "p2": float(row["p2"]),
                    "init_mailly": int(row["init_mailly"]),
                    "init_moulin": int(row["init_moulin"]),
                    "seed": int(row["seed"]),
                },
            )
        )


    t1 = time.perf_counter()
    threads = []


    # Start worker threads
    for _ in range(n_threads):
        th = threading.Thread(
            target=_thread_worker,
            args=(job_queue, par_results, par_timeseries, lock, args.plot, global_stats),
            daemon=True,
        )
        th.start()
        threads.append(th)


    job_queue.join()


    for th in threads:
        th.join(timeout=0.1)


    par_time = time.perf_counter() - t1



    results_df = pd.DataFrame(par_results).sort_values("run_id").reset_index(drop=True)
    metrics_file = out_dir / "metrics.csv"
    results_df.to_csv(metrics_file, index=False)


    speedup = (seq_time / par_time) if par_time > 0 else float("inf")


    perf_text = (
        "Performance comparison (sequential vs threads)\n"
        f"Sequential time (s): {seq_time:.6f}\n"
        f"Threaded time (s):   {par_time:.6f}\n"
        f"Threads used:        {n_threads}\n"
        f"Speedup:             {speedup:.3f}x\n"
        f"Global stats (locked): {global_stats}\n"
    )
    print(perf_text)


    perf_file = out_dir / "performance.txt"
    with open(perf_file, "w", encoding="utf-8") as f:
        #document observed performance gains
        f.write(perf_text)


    # Optional plots 
    if args.plot and not results_df.empty:
        # Timeseries for up to 4 runs 
        for run_id, metrics in sorted(par_timeseries.items()):
            x = list(range(len(metrics["mailly"])))


            fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)


            axes[0].plot(x, metrics["mailly"], label="Mailly bikes")
            axes[0].plot(x, metrics["moulin"], label="Moulin bikes")
            axes[0].set_ylabel("Bikes")
            axes[0].set_title(f"Run {run_id} timeseries (threaded)")
            axes[0].grid(True, alpha=0.3)
            axes[0].legend()


            axes[1].plot(x, metrics["unmet_mailly"], label="Unmet Mailly")
            axes[1].plot(x, metrics["unmet_moulin"], label="Unmet Moulin")
            axes[1].plot(x, metrics["final_imbalance"], label="Imbalance (mailly - moulin)")
            axes[1].set_xlabel("Step")
            axes[1].set_ylabel("Count / Imbalance")
            axes[1].grid(True, alpha=0.3)
            axes[1].legend()


            fig.tight_layout()
            fig.savefig(out_dir / f"timeseries_run_{run_id}.png", dpi=150)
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




if __name__ == "__main__":
    main()
