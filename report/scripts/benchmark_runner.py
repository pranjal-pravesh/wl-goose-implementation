#!/usr/bin/env python3
"""
GOOSE vs Classical Heuristics Benchmark Runner
Compares WLGoose heuristic against standard heuristics like h_ff, h_max, etc.
"""

import os
import sys
import json
import time
import subprocess
import argparse
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import csv

# Add the parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

class BenchmarkRunner:
    def __init__(self, goose_root: str):
        self.goose_root = Path(goose_root)
        self.report_dir = self.goose_root / "report"
        self.results_dir = self.report_dir / "results"
        self.data_dir = self.report_dir / "data"
        
        # Ensure directories exist
        self.results_dir.mkdir(exist_ok=True)
        self.data_dir.mkdir(exist_ok=True)
        
        # Standard heuristics to compare against
        self.baseline_heuristics = {
            "h_ff": "ff()",
            "h_max": "max()",
            "h_add": "add()",
            "h_cea": "cea()",
            "h_cg": "cg()",
            "h_goalcount": "goalcount()"
        }
        
        # Test domains and their models
        self.test_domains = {
            "blocksworld": "ipc23lt-blocksworld.model",
            "ferry": "ipc23lt-ferry.model", 
            "miconic": "ipc23lt-miconic.model"
        }
        
    def run_planner(self, domain_path: str, problem_path: str, 
                   search_config: str, timeout: int = 300) -> Dict:
        """Run a single planning instance and collect metrics."""
        
        cmd = [
            sys.executable, 
            str(self.goose_root / "ext/planners/scorpion/fast-downward.py"),
            "--plan-file", "sas_plan",
            "--search-time-limit", str(timeout),
            "--sas-file", "intermediate.tmp",
            domain_path,
            problem_path,
            "--search", search_config
        ]
        
        env = os.environ.copy()
        # Add paths needed for fast-downward to find modules
        python_paths = [
            str(self.goose_root / "ext" / "wlplan"),
            str(self.goose_root / "ext" / "planners" / "scorpion" / "src")
        ]
        existing_path = env.get('PYTHONPATH', '')
        if existing_path:
            python_paths.append(existing_path)
        env["PYTHONPATH"] = os.pathsep.join(python_paths)
        
        start_time = time.time()
        try:
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=timeout,
                cwd=self.goose_root,
                env=env
            )
            
            wall_time = time.time() - start_time
            
            # Check for build errors
            if result.returncode == 36:  # DRIVER_INPUT_ERROR
                error_msg = result.stderr if result.stderr else result.stdout
                if "Could not find build" in error_msg or "Please run" in error_msg:
                    print(f"      ERROR: Planner not built. Please run: cd ext/planners/scorpion && python build.py")
                    return {
                        "solved": False,
                        "plan_length": None,
                        "search_time": None,
                        "expanded_states": None,
                        "evaluated_states": None,
                        "generated_states": None,
                        "peak_memory": None,
                        "wall_time": wall_time,
                        "exit_code": result.returncode,
                        "timeout": False,
                        "error": "Planner not built"
                    }
            
            # Parse output for metrics
            metrics = self._parse_output(result.stdout, result.stderr)
            metrics["wall_time"] = wall_time
            metrics["exit_code"] = result.returncode
            metrics["timeout"] = False
            
            # Store error output if planner failed
            if result.returncode != 0 and not metrics.get("solved"):
                error_lines = (result.stderr + "\n" + result.stdout).split('\n')[:5]
                metrics["error_preview"] = "\n".join([line for line in error_lines if line.strip()])
            
            return metrics
            
        except subprocess.TimeoutExpired:
            return {
                "wall_time": timeout,
                "exit_code": -1,
                "timeout": True,
                "solved": False,
                "plan_length": None,
                "search_time": None,
                "expanded_states": None,
                "evaluated_states": None,
                "generated_states": None
            }
            
    def _parse_output(self, stdout: str, stderr: str) -> Dict:
        """Parse planner output to extract metrics."""
        metrics = {
            "solved": False,
            "plan_length": None,
            "search_time": None,
            "expanded_states": None,
            "evaluated_states": None,
            "generated_states": None,
            "peak_memory": None
        }
        
        lines = stdout.split('\n') + stderr.split('\n')
        
        for line in lines:
            line = line.strip()
            
            if "Solution found" in line:
                metrics["solved"] = True
            elif "Plan length:" in line:
                try:
                    metrics["plan_length"] = int(line.split()[-2])
                except:
                    pass
            elif "Search time:" in line:
                try:
                    metrics["search_time"] = float(line.split()[-1].rstrip('s'))
                except:
                    pass
            elif "Expanded" in line and "state(s)" in line:
                try:
                    # Format: "[t=..., KB] Expanded 84 state(s)." - extract number after "Expanded"
                    match = re.search(r'Expanded\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["expanded_states"] = int(match.group(1))
                except:
                    pass
            elif "Evaluated" in line and "state(s)" in line:
                try:
                    match = re.search(r'Evaluated\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["evaluated_states"] = int(match.group(1))
                except:
                    pass
            elif "Generated" in line and "state(s)" in line:
                try:
                    match = re.search(r'Generated\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["generated_states"] = int(match.group(1))
                except:
                    pass
            elif "Peak memory:" in line:
                try:
                    metrics["peak_memory"] = int(line.split()[-2])
                except:
                    pass
                    
        return metrics
    
    def run_comparison_suite(self, max_problems: int = 5) -> None:
        """Run comprehensive comparison between WLGoose and baseline heuristics."""
        
        # Check if planner is built
        build_path = self.goose_root / "ext/planners/scorpion/builds/release/bin"
        if not build_path.exists():
            print("\n" + "="*60)
            print("ERROR: Planner not built!")
            print("="*60)
            print("The Fast Downward planner needs to be built before running benchmarks.")
            print("\nTo build the planner, run:")
            print("  cd ext/planners/scorpion")
            print("  python build.py")
            print("\nNote: Building requires CMake and a C++ compiler.")
            print("On Windows, you may need Visual Studio with C++ support.")
            print("="*60)
            return
        
        results = []
        
        for domain_name, model_file in self.test_domains.items():
            print(f"\n=== Testing {domain_name.upper()} ===")
            
            # Get test problems
            domain_path = self.goose_root / f"benchmarks/ipc23lt/{domain_name}/domain.pddl"
            test_dir = self.goose_root / f"benchmarks/ipc23lt/{domain_name}/testing"
            
            if not domain_path.exists() or not test_dir.exists():
                print(f"Skipping {domain_name}: files not found")
                continue
                
            # Get problem files
            problem_files = sorted([f for f in test_dir.glob("*.pddl")])[:max_problems]
            
            for problem_file in problem_files:
                problem_name = problem_file.stem
                print(f"\n  Testing {problem_name}...")
                
                # Test WLGoose
                print("    Running WLGoose...")
                wlgoose_config = f'eager_greedy([wlgoose(model_file="pretrained_models/{model_file}.params")])'
                wlgoose_result = self.run_planner(
                    str(domain_path), 
                    str(problem_file), 
                    wlgoose_config
                )
                wlgoose_result.update({
                    "domain": domain_name,
                    "problem": problem_name,
                    "heuristic": "wlgoose",
                    "config": wlgoose_config
                })
                results.append(wlgoose_result)
                
                # Test baseline heuristics
                for heur_name, heur_func in self.baseline_heuristics.items():
                    print(f"    Running {heur_name}...")
                    baseline_config = f'eager_greedy([{heur_func}])'
                    baseline_result = self.run_planner(
                        str(domain_path),
                        str(problem_file),
                        baseline_config
                    )
                    baseline_result.update({
                        "domain": domain_name,
                        "problem": problem_name,
                        "heuristic": heur_name,
                        "config": baseline_config
                    })
                    results.append(baseline_result)
                    
        # Save results
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = self.results_dir / f"comparison_results_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
            
        # Also save as CSV for easy analysis
        csv_file = self.results_dir / f"comparison_results_{timestamp}.csv"
        if results:
            # Collect all possible fieldnames from all results
            all_fieldnames = set()
            for result in results:
                all_fieldnames.update(result.keys())
            # Sort fieldnames for consistent output
            fieldnames = sorted(all_fieldnames)
            
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
                
        print(f"\n=== Results saved to {results_file} and {csv_file} ===")
        
        # Generate summary
        self._generate_summary(results)
        
    def _generate_summary(self, results: List[Dict]) -> None:
        """Generate a summary of the comparison results."""
        
        print("\n" + "="*60)
        print("BENCHMARK SUMMARY")
        print("="*60)
        
        # Group by domain and problem
        by_problem = {}
        for result in results:
            key = (result["domain"], result["problem"])
            if key not in by_problem:
                by_problem[key] = {}
            by_problem[key][result["heuristic"]] = result
            
        # Compare WLGoose vs others
        wlgoose_wins = {"speed": 0, "quality": 0, "solved": 0}
        total_comparisons = 0
        
        for (domain, problem), heuristics in by_problem.items():
            if "wlgoose" not in heuristics:
                continue
                
            wlgoose = heuristics["wlgoose"]
            solved_mark = "OK" if wlgoose['solved'] else "FAIL"
            print(f"\n{domain}/{problem}:")
            print(f"  WLGoose: {solved_mark} "
                  f"({wlgoose.get('plan_length', 'N/A')} steps, "
                  f"{wlgoose.get('search_time', 'N/A')}s, "
                  f"{wlgoose.get('expanded_states', 'N/A')} expanded)")
            
            for heur_name, result in heuristics.items():
                if heur_name == "wlgoose":
                    continue
                    
                total_comparisons += 1
                
                solved_mark = "OK" if result['solved'] else "FAIL"
                print(f"  {heur_name:10}: {solved_mark} "
                      f"({result.get('plan_length', 'N/A')} steps, "
                      f"{result.get('search_time', 'N/A')}s, "
                      f"{result.get('expanded_states', 'N/A')} expanded)")
                
                # Count wins
                if wlgoose["solved"] and not result["solved"]:
                    wlgoose_wins["solved"] += 1
                elif wlgoose["solved"] and result["solved"]:
                    if (wlgoose.get("search_time", float('inf')) < 
                        result.get("search_time", float('inf'))):
                        wlgoose_wins["speed"] += 1
                    if (wlgoose.get("plan_length", float('inf')) <= 
                        result.get("plan_length", float('inf'))):
                        wlgoose_wins["quality"] += 1
        
        print(f"\n" + "="*60)
        print("OVERALL COMPARISON")
        print("="*60)
        print(f"WLGoose solved more problems: {wlgoose_wins['solved']}/{total_comparisons}")
        print(f"WLGoose was faster: {wlgoose_wins['speed']}/{total_comparisons}")
        print(f"WLGoose found better/equal plans: {wlgoose_wins['quality']}/{total_comparisons}")


def main():
    parser = argparse.ArgumentParser(description="Run GOOSE vs Classical Heuristics Benchmark")
    parser.add_argument("--max-problems", type=int, default=5, 
                       help="Maximum number of problems per domain to test")
    parser.add_argument("--timeout", type=int, default=300,
                       help="Timeout per problem in seconds")
    
    args = parser.parse_args()
    
    # Get GOOSE root directory
    goose_root = Path(__file__).parent.parent.parent
    
    runner = BenchmarkRunner(str(goose_root))
    runner.run_comparison_suite(max_problems=args.max_problems)


if __name__ == "__main__":
    main()
