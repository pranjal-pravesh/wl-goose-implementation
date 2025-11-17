#!/usr/bin/env python3
"""
Analysis script for GOOSE benchmark results.
Generates detailed statistics, plots, and comparisons.
"""

import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from pathlib import Path
import argparse
from typing import Dict, List
import warnings
warnings.filterwarnings('ignore')

class ResultsAnalyzer:
    def __init__(self, results_file: str):
        self.results_file = Path(results_file)
        self.report_dir = self.results_file.parent.parent
        self.plots_dir = self.report_dir / "plots"
        self.plots_dir.mkdir(exist_ok=True)
        
        # Load results
        if self.results_file.suffix == '.json':
            with open(self.results_file) as f:
                data = json.load(f)
            self.df = pd.DataFrame(data)
        else:
            self.df = pd.read_csv(self.results_file)
            
        # Set up plotting style
        try:
            plt.style.use('seaborn-v0_8')
        except:
            plt.style.use('seaborn')
        sns.set_palette("husl")
        
    def generate_comprehensive_analysis(self):
        """Generate all analysis plots and statistics."""
        
        print("Generating comprehensive analysis...")
        
        # Basic statistics
        self._print_basic_stats()
        
        # Performance comparisons
        self._plot_solve_rates()
        self._plot_search_times()
        self._plot_plan_quality()
        self._plot_search_efficiency()
        
        # Domain-specific analysis
        self._plot_domain_comparison()
        
        # Detailed heuristic comparison
        self._plot_heuristic_comparison()
        
        # Generate summary report
        self._generate_report()
        
        print(f"Analysis complete! Plots saved to {self.plots_dir}")
        
    def _print_basic_stats(self):
        """Print basic statistics about the benchmark results."""
        
        print("\n" + "="*60)
        print("BASIC STATISTICS")
        print("="*60)
        
        total_runs = len(self.df)
        unique_problems = len(self.df.groupby(['domain', 'problem']))
        unique_heuristics = len(self.df['heuristic'].unique())
        
        print(f"Total benchmark runs: {total_runs}")
        print(f"Unique problems tested: {unique_problems}")
        print(f"Heuristics compared: {unique_heuristics}")
        print(f"Heuristics: {', '.join(sorted(self.df['heuristic'].unique()))}")
        
        # Solve rates by heuristic
        solve_rates = self.df.groupby('heuristic')['solved'].agg(['count', 'sum', 'mean'])
        solve_rates.columns = ['Total', 'Solved', 'Success_Rate']
        solve_rates['Success_Rate'] = solve_rates['Success_Rate'] * 100
        
        print(f"\nSolve Rates by Heuristic:")
        print(solve_rates.round(1))
        
    def _plot_solve_rates(self):
        """Plot success rates for each heuristic."""
        
        solve_rates = self.df.groupby('heuristic')['solved'].mean() * 100
        
        plt.figure(figsize=(12, 6))
        bars = plt.bar(solve_rates.index, solve_rates.values)
        
        # Highlight WLGoose
        for i, bar in enumerate(bars):
            if solve_rates.index[i] == 'wlgoose':
                bar.set_color('red')
                bar.set_alpha(0.8)
            else:
                bar.set_alpha(0.6)
                
        plt.title('Success Rate by Heuristic', fontsize=16, fontweight='bold')
        plt.xlabel('Heuristic')
        plt.ylabel('Success Rate (%)')
        plt.xticks(rotation=45)
        plt.grid(axis='y', alpha=0.3)
        
        # Add value labels on bars
        for i, v in enumerate(solve_rates.values):
            plt.text(i, v + 1, f'{v:.1f}%', ha='center', va='bottom', fontweight='bold')
            
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'solve_rates.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    def _plot_search_times(self):
        """Plot search time comparisons."""
        
        # Only include solved instances
        solved_df = self.df[self.df['solved'] == True].copy()
        
        if len(solved_df) == 0:
            print("No solved instances found for time analysis")
            return
            
        plt.figure(figsize=(14, 8))
        
        # Box plot of search times
        plt.subplot(2, 2, 1)
        sns.boxplot(data=solved_df, x='heuristic', y='search_time')
        plt.xticks(rotation=45)
        plt.title('Search Time Distribution')
        plt.yscale('log')
        
        # Mean search times
        plt.subplot(2, 2, 2)
        mean_times = solved_df.groupby('heuristic')['search_time'].mean()
        bars = plt.bar(mean_times.index, mean_times.values)
        
        # Highlight WLGoose
        for i, bar in enumerate(bars):
            if mean_times.index[i] == 'wlgoose':
                bar.set_color('red')
                
        plt.xticks(rotation=45)
        plt.title('Mean Search Time')
        plt.ylabel('Time (seconds)')
        plt.yscale('log')
        
        # Search time by domain
        plt.subplot(2, 2, 3)
        domain_times = solved_df.groupby(['domain', 'heuristic'])['search_time'].mean().unstack()
        domain_times.plot(kind='bar', ax=plt.gca())
        plt.title('Search Time by Domain')
        plt.xticks(rotation=45)
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # Speedup comparison (relative to h_ff)
        plt.subplot(2, 2, 4)
        if 'h_ff' in solved_df['heuristic'].values:
            speedups = []
            heuristics = []
            
            for heur in solved_df['heuristic'].unique():
                if heur == 'h_ff':
                    continue
                    
                # Calculate average speedup
                heur_times = solved_df[solved_df['heuristic'] == heur]['search_time']
                ff_times = solved_df[solved_df['heuristic'] == 'h_ff']['search_time']
                
                if len(heur_times) > 0 and len(ff_times) > 0:
                    speedup = ff_times.mean() / heur_times.mean()
                    speedups.append(speedup)
                    heuristics.append(heur)
                    
            if speedups:
                bars = plt.bar(heuristics, speedups)
                for i, bar in enumerate(bars):
                    if heuristics[i] == 'wlgoose':
                        bar.set_color('red')
                        
                plt.axhline(y=1, color='black', linestyle='--', alpha=0.5)
                plt.title('Speedup vs h_ff')
                plt.ylabel('Speedup Factor')
                plt.xticks(rotation=45)
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'search_times.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    def _plot_plan_quality(self):
        """Plot plan quality comparisons."""
        
        solved_df = self.df[self.df['solved'] == True].copy()
        
        if len(solved_df) == 0:
            return
            
        plt.figure(figsize=(12, 8))
        
        # Plan length distribution
        plt.subplot(2, 2, 1)
        sns.boxplot(data=solved_df, x='heuristic', y='plan_length')
        plt.xticks(rotation=45)
        plt.title('Plan Length Distribution')
        
        # Mean plan length
        plt.subplot(2, 2, 2)
        mean_lengths = solved_df.groupby('heuristic')['plan_length'].mean()
        bars = plt.bar(mean_lengths.index, mean_lengths.values)
        
        for i, bar in enumerate(bars):
            if mean_lengths.index[i] == 'wlgoose':
                bar.set_color('red')
                
        plt.xticks(rotation=45)
        plt.title('Mean Plan Length')
        
        # Plan length by domain
        plt.subplot(2, 2, 3)
        domain_lengths = solved_df.groupby(['domain', 'heuristic'])['plan_length'].mean().unstack()
        domain_lengths.plot(kind='bar', ax=plt.gca())
        plt.title('Plan Length by Domain')
        plt.xticks(rotation=45)
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # Quality comparison (relative to h_ff)
        plt.subplot(2, 2, 4)
        if 'h_ff' in solved_df['heuristic'].values:
            quality_ratios = []
            heuristics = []
            
            for heur in solved_df['heuristic'].unique():
                if heur == 'h_ff':
                    continue
                    
                heur_lengths = solved_df[solved_df['heuristic'] == heur]['plan_length']
                ff_lengths = solved_df[solved_df['heuristic'] == 'h_ff']['plan_length']
                
                if len(heur_lengths) > 0 and len(ff_lengths) > 0:
                    ratio = heur_lengths.mean() / ff_lengths.mean()
                    quality_ratios.append(ratio)
                    heuristics.append(heur)
                    
            if quality_ratios:
                bars = plt.bar(heuristics, quality_ratios)
                for i, bar in enumerate(bars):
                    if heuristics[i] == 'wlgoose':
                        bar.set_color('red')
                        
                plt.axhline(y=1, color='black', linestyle='--', alpha=0.5)
                plt.title('Plan Length Ratio vs h_ff')
                plt.ylabel('Length Ratio')
                plt.xticks(rotation=45)
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'plan_quality.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    def _plot_search_efficiency(self):
        """Plot search efficiency metrics."""
        
        solved_df = self.df[self.df['solved'] == True].copy()
        
        if len(solved_df) == 0:
            return
            
        plt.figure(figsize=(15, 10))
        
        # Expanded states
        plt.subplot(2, 3, 1)
        sns.boxplot(data=solved_df, x='heuristic', y='expanded_states')
        plt.xticks(rotation=45)
        plt.title('Expanded States')
        plt.yscale('log')
        
        # Evaluated states
        plt.subplot(2, 3, 2)
        sns.boxplot(data=solved_df, x='heuristic', y='evaluated_states')
        plt.xticks(rotation=45)
        plt.title('Evaluated States')
        plt.yscale('log')
        
        # Generated states
        plt.subplot(2, 3, 3)
        sns.boxplot(data=solved_df, x='heuristic', y='generated_states')
        plt.xticks(rotation=45)
        plt.title('Generated States')
        plt.yscale('log')
        
        # Efficiency ratios
        metrics = ['expanded_states', 'evaluated_states', 'generated_states']
        for i, metric in enumerate(metrics):
            plt.subplot(2, 3, i + 4)
            
            mean_values = solved_df.groupby('heuristic')[metric].mean()
            bars = plt.bar(mean_values.index, mean_values.values)
            
            for j, bar in enumerate(bars):
                if mean_values.index[j] == 'wlgoose':
                    bar.set_color('red')
                    
            plt.xticks(rotation=45)
            plt.title(f'Mean {metric.replace("_", " ").title()}')
            plt.yscale('log')
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'search_efficiency.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    def _plot_domain_comparison(self):
        """Plot domain-specific comparisons."""
        
        domains = self.df['domain'].unique()
        
        fig, axes = plt.subplots(len(domains), 2, figsize=(15, 5 * len(domains)))
        if len(domains) == 1:
            axes = axes.reshape(1, -1)
            
        for i, domain in enumerate(domains):
            domain_df = self.df[self.df['domain'] == domain]
            
            # Success rates by domain
            solve_rates = domain_df.groupby('heuristic')['solved'].mean() * 100
            bars = axes[i, 0].bar(solve_rates.index, solve_rates.values)
            
            for j, bar in enumerate(bars):
                if solve_rates.index[j] == 'wlgoose':
                    bar.set_color('red')
                    
            axes[i, 0].set_title(f'{domain.title()} - Success Rate')
            axes[i, 0].set_ylabel('Success Rate (%)')
            axes[i, 0].tick_params(axis='x', rotation=45)
            
            # Search times by domain (solved only)
            solved_domain = domain_df[domain_df['solved'] == True]
            if len(solved_domain) > 0:
                mean_times = solved_domain.groupby('heuristic')['search_time'].mean()
                bars = axes[i, 1].bar(mean_times.index, mean_times.values)
                
                for j, bar in enumerate(bars):
                    if mean_times.index[j] == 'wlgoose':
                        bar.set_color('red')
                        
                axes[i, 1].set_title(f'{domain.title()} - Mean Search Time')
                axes[i, 1].set_ylabel('Time (seconds)')
                axes[i, 1].set_yscale('log')
                axes[i, 1].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'domain_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    def _plot_heuristic_comparison(self):
        """Create detailed heuristic comparison matrix."""
        
        solved_df = self.df[self.df['solved'] == True].copy()
        
        if len(solved_df) == 0:
            return
            
        # Create comparison matrix
        heuristics = sorted(solved_df['heuristic'].unique())
        metrics = ['search_time', 'plan_length', 'expanded_states', 'evaluated_states']
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        axes = axes.flatten()
        
        for i, metric in enumerate(metrics):
            # Create heatmap data
            comparison_data = []
            
            for h1 in heuristics:
                row = []
                h1_values = solved_df[solved_df['heuristic'] == h1][metric]
                
                for h2 in heuristics:
                    h2_values = solved_df[solved_df['heuristic'] == h2][metric]
                    
                    if len(h1_values) > 0 and len(h2_values) > 0:
                        # Calculate ratio (h1/h2)
                        ratio = h1_values.mean() / h2_values.mean()
                        row.append(ratio)
                    else:
                        row.append(1.0)
                        
                comparison_data.append(row)
            
            # Plot heatmap
            im = axes[i].imshow(comparison_data, cmap='RdYlBu_r', aspect='auto')
            
            # Add text annotations
            for j in range(len(heuristics)):
                for k in range(len(heuristics)):
                    text = axes[i].text(k, j, f'{comparison_data[j][k]:.2f}',
                                      ha="center", va="center", color="black", fontsize=8)
            
            axes[i].set_xticks(range(len(heuristics)))
            axes[i].set_yticks(range(len(heuristics)))
            axes[i].set_xticklabels(heuristics, rotation=45)
            axes[i].set_yticklabels(heuristics)
            axes[i].set_title(f'{metric.replace("_", " ").title()} Ratios')
            
            # Add colorbar
            plt.colorbar(im, ax=axes[i])
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'heuristic_comparison_matrix.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    def _generate_report(self):
        """Generate a comprehensive text report."""
        
        report_file = self.report_dir / 'analysis_report.txt'
        
        with open(report_file, 'w') as f:
            f.write("GOOSE vs Classical Heuristics - Benchmark Analysis Report\n")
            f.write("=" * 60 + "\n\n")
            
            # Basic statistics
            f.write("BASIC STATISTICS\n")
            f.write("-" * 20 + "\n")
            f.write(f"Total benchmark runs: {len(self.df)}\n")
            f.write(f"Unique problems: {len(self.df.groupby(['domain', 'problem']))}\n")
            f.write(f"Heuristics tested: {', '.join(sorted(self.df['heuristic'].unique()))}\n\n")
            
            # Success rates
            f.write("SUCCESS RATES\n")
            f.write("-" * 15 + "\n")
            solve_rates = self.df.groupby('heuristic')['solved'].agg(['count', 'sum', 'mean'])
            solve_rates.columns = ['Total', 'Solved', 'Success_Rate']
            solve_rates['Success_Rate'] = solve_rates['Success_Rate'] * 100
            
            for heur, row in solve_rates.iterrows():
                f.write(f"{heur:12}: {row['Solved']:3}/{row['Total']:3} ({row['Success_Rate']:5.1f}%)\n")
            
            # Performance comparison (solved instances only)
            solved_df = self.df[self.df['solved'] == True]
            if len(solved_df) > 0:
                f.write(f"\nPERFORMANCE COMPARISON (Solved instances only)\n")
                f.write("-" * 45 + "\n")
                
                perf_stats = solved_df.groupby('heuristic').agg({
                    'search_time': ['mean', 'std'],
                    'plan_length': ['mean', 'std'],
                    'expanded_states': ['mean', 'std'],
                    'evaluated_states': ['mean', 'std']
                }).round(4)
                
                f.write(str(perf_stats))
                f.write("\n\n")
            
            # Domain-specific analysis
            f.write("DOMAIN-SPECIFIC ANALYSIS\n")
            f.write("-" * 25 + "\n")
            
            for domain in self.df['domain'].unique():
                domain_df = self.df[self.df['domain'] == domain]
                f.write(f"\n{domain.upper()}:\n")
                
                domain_solve_rates = domain_df.groupby('heuristic')['solved'].mean() * 100
                for heur, rate in domain_solve_rates.items():
                    f.write(f"  {heur:12}: {rate:5.1f}% success rate\n")
        
        print(f"Detailed report saved to {report_file}")


def main():
    parser = argparse.ArgumentParser(description="Analyze GOOSE benchmark results")
    parser.add_argument("results_file", help="Path to results JSON or CSV file")
    
    args = parser.parse_args()
    
    analyzer = ResultsAnalyzer(args.results_file)
    analyzer.generate_comprehensive_analysis()


if __name__ == "__main__":
    main()
