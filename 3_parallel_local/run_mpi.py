import argparse
import mpi4py
import matplotlib.pyplot as plt

from model import State, run_simulation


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
   #pass
    parser = argparse.ArgumentParser(
        description="Run parallel parameter sweep using MPI (mpi4py)."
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
        default="results/mpi_sweep",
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
    """Main function to run parallel parameter sweep using MPI.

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
        - Use the mpi4py module for parallel processing
    """
    import time
    from pathlib import Path
    import pandas as pd
    from mpi4py import MPI

    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()
    size = comm.Get_size()

    args = parse_args()

    out_dir = Path(args.out_dir)
    if rank == 0:
        out_dir.mkdir(parents=True, exist_ok=True)

    out_dir_str = comm.bcast(str(out_dir) if rank == 0 else None, root=0)
    out_dir = Path(out_dir_str)

    required_columns = ["steps", "p1", "p2", "init_mailly", "init_moulin", "seed"]

    if size == 1:
        if rank == 0:
            params_df = pd.read_csv(args.params)
            for col in required_columns:
                if col not in params_df.columns:
                    raise ValueError(f"Missing required column: {col}")

            results = []
            t0 = time.perf_counter()
            for run_id, (_, row) in enumerate(params_df.iterrows()):
                metrics = run_simulation(
                    initial_mailly=int(row["init_mailly"]),
                    initial_moulin=int(row["init_moulin"]),
                    steps=int(row["steps"]),
                    p1=float(row["p1"]),
                    p2=float(row["p2"]),
                    seed=int(row["seed"]),
                )
                results.append(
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
            seq_time = time.perf_counter() - t0

            results_df = pd.DataFrame(results).sort_values("run_id").reset_index(drop=True)
            results_df.to_csv(out_dir / "metrics.csv", index=False)

            perf_text = (
                f"MPI size: {size}\n"
                f"Sequential-only time (s): {seq_time:.6f}\n"
                "Notes:\n"
                "- MPI was launched with -n 1 so no distribution occurred.\n"
            )
            print(perf_text)
            (out_dir / "performance.txt").write_text(perf_text, encoding="utf-8")

            if args.plot and not results_df.empty:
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
                plt.show()

        return

    
    WORK_TAG = 1
    STOP_TAG = 2
    RESULT_TAG = 3

    if rank == 0:
        params_df = pd.read_csv(args.params)
        for col in required_columns:
            if col not in params_df.columns:
                raise ValueError(f"Missing required column: {col}")

        tasks = []
        for run_id, (_, row) in enumerate(params_df.iterrows()):
            tasks.append(
                {
                    "run_id": run_id,
                    "steps": int(row["steps"]),
                    "p1": float(row["p1"]),
                    "p2": float(row["p2"]),
                    "init_mailly": int(row["init_mailly"]),
                    "init_moulin": int(row["init_moulin"]),
                    "seed": int(row["seed"]),
                }
            )

        t_seq0 = time.perf_counter()
        for task in tasks:
            _ = run_simulation(
                initial_mailly=task["init_mailly"],
                initial_moulin=task["init_moulin"],
                steps=task["steps"],
                p1=task["p1"],
                p2=task["p2"],
                seed=task["seed"],
            )
        seq_time = time.perf_counter() - t_seq0

        # MPI distributed timing
        t_mpi0 = time.perf_counter()

        results = []
        next_task_idx = 0
        n_tasks = len(tasks)
        n_workers = size - 1

        # Send initial tasks 
        for worker_rank in range(1, size):
            if next_task_idx < n_tasks:
                comm.send(tasks[next_task_idx], dest=worker_rank, tag=WORK_TAG)
                next_task_idx += 1
            else:
                comm.send(None, dest=worker_rank, tag=STOP_TAG)

        completed = 0
        while completed < n_tasks:
            result = comm.recv(source=MPI.ANY_SOURCE, tag=RESULT_TAG)
            src = result["worker_rank"]
            results.append(result["data"])
            completed += 1

            if next_task_idx < n_tasks:
                comm.send(tasks[next_task_idx], dest=src, tag=WORK_TAG)
                next_task_idx += 1
            else:
                comm.send(None, dest=src, tag=STOP_TAG)

        mpi_time = time.perf_counter() - t_mpi0
        speedup = (seq_time / mpi_time) if mpi_time > 0 else float("inf")

        results_df = pd.DataFrame(results).sort_values("run_id").reset_index(drop=True)
        results_df.to_csv(out_dir / "metrics.csv", index=False)

        perf_text = (
            f"MPI size: {size} (workers={n_workers})\n"
            f"Sequential time (s): {seq_time:.6f}\n"
            f"MPI time (s): {mpi_time:.6f}\n"
            f"Speedup: {speedup:.3f}x\n"
            "Notes (limits/bottlenecks):\n"
            "- If tasks are small, MPI communication/scheduling overhead can reduce speedup.\n"
            "- Load imbalance can occur if some parameter sets take longer than others.\n"
            "- File I/O and plotting remain centralized on rank 0.\n"
        )
        print(perf_text)
        (out_dir / "performance.txt").write_text(perf_text, encoding="utf-8")

        # Optional plots
        if args.plot and not results_df.empty:
            # Timing comparison plot
            fig = plt.figure(figsize=(6, 4))
            labels = ["Sequential", f"MPI (n={size})"]
            values = [seq_time, mpi_time]
            plt.bar(labels, values)
            plt.ylabel("Time (seconds)")
            plt.title("Runtime comparison")
            plt.grid(True, axis="y", alpha=0.3)
            for i, v in enumerate(values):
                plt.text(i, v, f"{v:.4f}s", ha="center", va="bottom")
            fig.tight_layout()
            fig.savefig(out_dir / "timing_comparison.png", dpi=150)
            plt.close(fig)

            # Aggregated metrics plot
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
            plt.show()

    else:
        from mpi4py import MPI  # ensure MPI is available in worker too
        while True:
            status = MPI.Status()
            task = comm.recv(source=0, tag=MPI.ANY_TAG, status=status)

            if status.Get_tag() == STOP_TAG or task is None:
                break

            metrics = run_simulation(
                initial_mailly=int(task["init_mailly"]),
                initial_moulin=int(task["init_moulin"]),
                steps=int(task["steps"]),
                p1=float(task["p1"]),
                p2=float(task["p2"]),
                seed=int(task["seed"]),
            )

            data = {
                "run_id": int(task["run_id"]),
                "steps": int(task["steps"]),
                "p1": float(task["p1"]),
                "p2": float(task["p2"]),
                "init_mailly": int(task["init_mailly"]),
                "init_moulin": int(task["init_moulin"]),
                "seed": int(task["seed"]),
                "final_mailly": metrics["mailly"][-1],
                "final_moulin": metrics["moulin"][-1],
                "final_unmet_mailly": metrics["unmet_mailly"][-1],
                "final_unmet_moulin": metrics["unmet_moulin"][-1],
                "final_imbalance": metrics["final_imbalance"][-1],
            }

            comm.send({"worker_rank": rank, "data": data}, dest=0, tag=RESULT_TAG)


if __name__ == "__main__":
    main()
