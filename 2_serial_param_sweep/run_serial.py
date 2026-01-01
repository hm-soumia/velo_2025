
import argparse
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

from model import run_simulation


def parse_args():
    """Parse command line arguments for serial parameter sweep.

    Returns:
        Parsed arguments containing:
        - params: Path to CSV file with parameter combinations
        - out_dir: Output directory for results
        - plot: Boolean flag to generate plots after run
        - smooth_window: Window size for smoothing timeseries (default: 1, no smoothing)

    Note:
        Use argparse.ArgumentParser to define all required and optional arguments
    """
    parser = argparse.ArgumentParser(
        description='Run serial parameter sweep for bike-sharing simulation'
    )
    
    parser.add_argument(
        '--params',
        type=str,
        required=True,
        help='Path to CSV file with parameter combinations'
    )
    
    parser.add_argument(
        '--out-dir',
        type=str,
        default='results/serial_sweep',
        help='Output directory for results'
    )
    
    parser.add_argument(
        '--plot',
        action='store_true',
        help='Generate plots after run'
    )
    
    parser.add_argument(
        '--smooth-window',
        type=int,
        default=1,
        help='Window size for smoothing timeseries (default: 1, no smoothing)'
    )
    
    return parser.parse_args()


def smooth_data(data, window_size):
    """Apply simple moving average smoothing to data."""
    if window_size <= 1:
        return data
    
    smoothed = []
    for i in range(len(data)):
        start = max(0, i - window_size + 1)
        window = data[start:i+1]
        smoothed.append(sum(window) / len(window))
    return smoothed


def main():
    """Main function to run serial parameter sweep.

    This function should:
    1. Parse command line arguments
    2. Read parameter combinations from CSV file
    3. Run simulations serially for each parameter combination
    4. Collect and aggregate results
    5. Save aggregated results to CSV files
    6. Optionally generate plots

    Expected parameter CSV columns:
    - init_mailly: Initial bikes at Mailly
    - init_moulin: Initial bikes at Moulin
    - steps: Number of simulation steps
    - p1: Probability Mailly->Moulin
    - p2: Probability Moulin->Mailly
    - seed: Random seed

    Output files:
    - metrics.csv: Aggregated metrics for all runs
    - Optional plots: PNG files for timeseries and metrics visualization

    Note:
        - Process each row in the parameters file as a separate simulation run
        - Add run_id to track individual simulations
        - **OPTIONAL**: plot timeseries for both stations
        - **OPTIONAL**: Handle smoothing for timeseries plots if requested
    """
    args = parse_args()
    
    # Create output directory
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # Read parameter combinations
    params_df = pd.read_csv(args.params)
    print(f"Loaded {len(params_df)} parameter combinations from {args.params}")
    
    # Verify required columns
    required_columns = ['init_mailly', 'init_moulin', 'steps', 'p1', 'p2', 'seed']
    for col in required_columns:
        if col not in params_df.columns:
            raise ValueError(f"Missing required column: {col}")
    
    # List to store aggregated results
    all_results = []
    
    print("Starting serial parameter sweep...")
    
    # Run simulations serially
    for run_id, (index, params) in enumerate(params_df.iterrows()):
        print(f"  Running simulation {run_id + 1}/{len(params_df)}...")
        
        # Run simulation with explicit type conversion
        metrics = run_simulation(
            initial_mailly=int(params['init_mailly']),
            initial_moulin=int(params['init_moulin']),
            steps=int(params['steps']),
            p1=float(params['p1']),
            p2=float(params['p2']),
            seed=int(params['seed'])   # <-- critical fix
        )
        
        # Extract summary metrics
        result = {
            'run_id': run_id,
            'init_mailly': int(params['init_mailly']),
            'init_moulin': int(params['init_moulin']),
            'steps': int(params['steps']),
            'p1': float(params['p1']),
            'p2': float(params['p2']),
            'seed': int(params['seed']),
            'final_mailly': metrics['mailly'][-1],
            'final_moulin': metrics['moulin'][-1],
            'final_unmet_mailly': metrics['unmet_mailly'][-1],
            'final_unmet_moulin': metrics['unmet_moulin'][-1],
            'final_imbalance': metrics['final_imbalance']
        }
        all_results.append(result)
    
    # Save aggregated results to CSV
    results_df = pd.DataFrame(all_results)
    metrics_file = out_dir / 'metrics.csv'
    results_df.to_csv(metrics_file, index=False)
    print(f"\nAggregated metrics saved to: {metrics_file}")
    
    # Generate plots if requested
    if args.plot:
        # Plot 1: Final bike counts vs probabilities
        plt.figure(figsize=(12, 5))
        
        plt.subplot(1, 2, 1)
        plt.scatter(results_df['p1'], results_df['final_mailly'], alpha=0.7)
        plt.xlabel('Probability Mailly->Moulin (p1)')
        plt.ylabel('Final bikes at Mailly')
        plt.title('Final Mailly bikes vs p1')
        plt.grid(True, alpha=0.3)
        
        plt.subplot(1, 2, 2)
        plt.scatter(results_df['p2'], results_df['final_moulin'], alpha=0.7)
        plt.xlabel('Probability Moulin->Mailly (p2)')
        plt.ylabel('Final bikes at Moulin')
        plt.title('Final Moulin bikes vs p2')
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plot1_file = out_dir / 'parameter_impact.png'
        plt.savefig(plot1_file, dpi=150)
        plt.close()
        
        # Plot 2: Time series for first simulation
        if len(params_df) > 0:
            first_params = params_df.iloc[0]
            first_metrics = run_simulation(
                initial_mailly=int(first_params['init_mailly']),
                initial_moulin=int(first_params['init_moulin']),
                steps=int(first_params['steps']),
                p1=float(first_params['p1']),
                p2=float(first_params['p2']),
                seed=int(first_params['seed'])
            )
            
            plt.figure(figsize=(10, 6))
            
            mailly_data = first_metrics['mailly']
            moulin_data = first_metrics['moulin']
            
            if args.smooth_window > 1:
                mailly_data = smooth_data(mailly_data, args.smooth_window)
                moulin_data = smooth_data(moulin_data, args.smooth_window)
            
            time_steps = list(range(len(mailly_data)))
            plt.plot(time_steps, mailly_data, label='Mailly', linewidth=2)
            plt.plot(time_steps, moulin_data, label='Moulin', linewidth=2)
            
            plt.xlabel('Time Step')
            plt.ylabel('Number of Bikes')
            plt.title(f'Time Series (Run 0): p1={first_params["p1"]}, p2={first_params["p2"]}')
            plt.legend()
            plt.grid(True, alpha=0.3)
            
            plot2_file = out_dir / 'timeseries_example.png'
            plt.savefig(plot2_file, dpi=150)
            plt.close()
            
            print(f"Plots saved to: {plot1_file} and {plot2_file}")
        else:
            print(f"Plot saved to: {plot1_file}")
    
    # Print summary
   

if __name__ == "__main__":
    main()
