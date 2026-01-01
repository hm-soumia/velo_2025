import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from model import State, run_simulation


def parse_args():
    """Parse command line arguments for single simulation run.
    
    Returns:
        Parsed arguments containing:
        - steps: Number of simulation steps
        - p1: Probability of movement from Mailly to Moulin
        - p2: Probability of movement from Moulin to Mailly
        - init_mailly: Initial bikes at Mailly station
        - init_moulin: Initial bikes at Moulin station
        - seed: Random seed (default: 0)
        - out_csv: Output CSV file path
        - plot: Boolean flag to generate plots
    
    Note:
        Use argparse.ArgumentParser to define all required and optional arguments
    """
    # TODO: Implement argument parsing
   # pass
    parser = argparse.ArgumentParser(
        description='Run a single bike-sharing simulation between Mailly and Moulin stations'
    )
    
    parser.add_argument(
        '--steps',
        type=int,
        required=True,
        help='Number of simulation steps to run'
    )
    
    parser.add_argument(
        '--p1',
        type=float,
        required=True,
        help='Probability of movement from Mailly to Moulin (0.0 to 1.0)'
    )
    parser.add_argument(
        '--p2',
        type=float,
        required=True,
        help='Probability of movement from Moulin to Mailly (0.0 to 1.0)'
    )
    
    parser.add_argument(
        '--init_mailly',
        type=int,
        required=True,
        help='Initial number of bikes at Mailly station'
    )
    
    parser.add_argument(
        '--init_moulin',
        type=int,
        required=True,
        help='Initial number of bikes at Moulin station'
    )
    
    #  arguments added
    parser.add_argument(
        '--seed',
        type=int,
        default=0,
        help='Random seed for reproducibility (default: 0)'
    )
    parser.add_argument(
        '--out_csv',
        type=str,
        default='results/simulation_results.csv',
        help='Output CSV file path for time series data (default: results/simulation_results.csv)'
    )
    
    parser.add_argument(
        '--out_metrics',
        type=str,
        default='results/simulation_metrics.csv',
        help='Output CSV file path for metrics (default: results/simulation_metrics.csv)'
    )
    
    parser.add_argument(
        '--plot',
        action='store_true',
        help='Generate and save plots of bike counts over time'
    )
    
    parser.add_argument(
        '--plot_file',
        type=str,
        default='results/simulation_plot.png',
        help='Output file path for plot (default: results/simulation_plot.png)'
    )
    
    return parser.parse_args()

def save_metrics(metrics: dict, filepath: Path):
    """Save metrics dictionary to a CSV file.
    
    Args:
        metrics: Dictionary containing simulation metrics
        filepath: Path where to save the metrics CSV
    """
    metrics_df = pd.DataFrame([metrics])
    metrics_df.to_csv(filepath, index=False)
    print(f"Metrics saved to: {filepath}")


def generate_plot(time_series_df: pd.DataFrame, filepath: Path, p1: float, p2: float):
    """Generate and save a plot of bike counts over time.
    
    Args:
        time_series_df: DataFrame with columns ['time', 'mailly', 'moulin']
        filepath: Path where to save the plot image
        p1: Probability from Mailly to Moulin
        p2: Probability from Moulin to Mailly
    """
    plt.figure(figsize=(10, 6))
    
    # Plot bike counts for both stations
    plt.plot(time_series_df['time'], time_series_df['mailly'], 
             label='Mailly Station', linewidth=2, alpha=0.8)
    plt.plot(time_series_df['time'], time_series_df['moulin'], 
             label='Moulin Station', linewidth=2, alpha=0.8)
    
    plt.xlabel('Time Step', fontsize=12)
    plt.ylabel('Number of Bikes', fontsize=12)
    plt.title(f'Bike Sharing Simulation: p1={p1}, p2={p2}', fontsize=14, fontweight='bold')
    
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=11)
    
    plt.tight_layout()
    plt.savefig(filepath, dpi=150)
    plt.close()
    
    print(f"Plot saved to: {filepath}")


def main():
    """Main function to run a single bike-sharing simulation.
    
    This function should:
    1. Parse command line arguments
    2. Run the simulation with specified parameters
    3. Save results to CSV files (timeseries and metrics)
    4. Optionally generate and save plots
    
    Output files:
    - Timeseries data: CSV with time, mailly, moulin columns
    - Metrics data: CSV with key-value pairs of simulation metrics
    - Optional plot: PNG showing bike counts over time for both stations
    
    Note:
        Create output directories if they don't exist
        Save metrics as tab-separated key-value pairs
    """
    # TODO: Implement main simulation workflow
    # pass
    args = parse_args()
    
    for path in [args.out_csv, args.out_metrics, args.plot_file]:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    
    # Print simulation parameters
    print("="*60)
    print("BIKE SHARING SIMULATION - SINGLE RUN")
    print("="*60)
    print(f"Simulation Steps: {args.steps}")
    print(f"Probability Mailly->Moulin (p1): {args.p1}")
    print(f"Probability Moulin->Mailly (p2): {args.p2}")
    print(f"Initial bikes at Mailly: {args.init_mailly}")
    print(f"Initial bikes at Moulin: {args.init_moulin}")
    print(f"Random seed: {args.seed}")
    print("="*60)

    print("Running simulation...")
    time_series_df, metrics = run_simulation(
        initial_mailly=args.init_mailly,
        initial_moulin=args.init_moulin,
        steps=args.steps,
        p1=args.p1,
        p2=args.p2,
        seed=args.seed
    )
    
    time_series_df.to_csv(args.out_csv, index=False)
    print(f"Time series data saved to: {args.out_csv}")
    
    # Save metrics to CSV
    save_metrics(metrics, Path(args.out_metrics))

    # summary of results
    print("\n" + "="*60)
    print("SIMULATION RESULTS SUMMARY")
    print("="*60)
    print(f"Final bikes at Mailly: {metrics['mailly']}")
    print(f"Final bikes at Moulin: {metrics['moulin']}")
    print(f"Unmet requests at Mailly: {metrics['unmet_mailly']}")
    print(f"Unmet requests at Moulin: {metrics['unmet_moulin']}")
    print(f"Final imbalance (Mailly - Moulin): {metrics['final_imbalance']}")
    print("="*60)
    
    # Generate plot if requested
    if args.plot:
        generate_plot(time_series_df, Path(args.plot_file), args.p1, args.p2)
    summary = {
        'parameters': {
            'steps': args.steps,
            'p1': args.p1,
            'p2': args.p2,
            'init_mailly': args.init_mailly,
            'init_moulin': args.init_moulin,
            'seed': args.seed
        },
        'results': metrics
    }
    
    summary_file = Path(args.out_csv).parent / 'simulation_summary.json'
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\nSummary saved to: {summary_file}")
    print("Simulation completed successfully!")


if __name__ == "__main__":
    main()
