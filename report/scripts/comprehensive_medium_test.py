#!/usr/bin/env python3
"""
Comprehensive test of WLGoose vs classical heuristics on MANY medium problems
to get robust statistics showing learned heuristic advantages
"""

import os
import sys
import subprocess
import time
import re
from pathlib import Path
import json
import glob

def run_single_test(domain_path, problem_path, search_config, timeout=180):
    """Run a single test and return detailed metrics."""
    
    goose_root = Path(__file__).parent.parent.parent
    
    cmd = [
        sys.executable, 
        str(goose_root / "ext/planners/scorpion/fast-downward.py"),
        "--plan-file", "sas_plan",
        "--search-time-limit", str(timeout),
        "--sas-file", "intermediate.tmp",
        str(domain_path),
        str(problem_path),
        "--search", search_config
    ]
    
    env = os.environ.copy()
    # Add paths needed for fast-downward to find modules
    python_paths = [
        str(goose_root / "ext" / "wlplan"),
        str(goose_root / "ext" / "planners" / "scorpion" / "src")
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
            cwd=goose_root,
            env=env
        )
        
        wall_time = time.time() - start_time
        
        # Parse detailed metrics
        solved = "Solution found" in result.stdout
        plan_length = None
        search_time = None
        expanded = None
        evaluated = None
        
        for line in result.stdout.split('\n'):
            if "Plan length:" in line:
                try:
                    plan_length = int(line.split()[-2])
                except:
                    pass
            elif "Search time:" in line:
                try:
                    search_time = float(line.split()[-1].rstrip('s'))
                except:
                    pass
            elif "Expanded" in line and "state(s)" in line:
                try:
                    match = re.search(r'Expanded\s+(\d+)\s+state\(s\)', line)
                    if match:
                        expanded = int(match.group(1))
                except:
                    pass
            elif "Evaluated" in line and "state(s)" in line:
                try:
                    match = re.search(r'Evaluated\s+(\d+)\s+state\(s\)', line)
                    if match:
                        evaluated = int(match.group(1))
                except:
                    pass
        
        return {
            "solved": solved,
            "wall_time": wall_time,
            "plan_length": plan_length,
            "search_time": search_time,
            "expanded_states": expanded,
            "evaluated_states": evaluated,
            "exit_code": result.returncode
        }
        
    except subprocess.TimeoutExpired:
        return {
            "solved": False,
            "wall_time": timeout,
            "plan_length": None,
            "search_time": None,
            "expanded_states": None,
            "evaluated_states": None,
            "exit_code": -1
        }

def get_medium_problems(goose_root):
    """Get a comprehensive list of medium-sized problems."""
    
    problems = []
    
    # Blocksworld medium problems
    domain = "blocksworld"
    model = "ipc23lt-blocksworld.model"
    test_dir = goose_root / f"benchmarks/ipc23lt/{domain}/testing"
    
    # Get problems p0_05 through p1_20 (medium range)
    for problem_file in sorted(test_dir.glob("p0_*.pddl")):
        problem_num = int(problem_file.stem.split('_')[1])
        if 5 <= problem_num <= 20:
            problems.append((domain, problem_file.name, model))
    
    for problem_file in sorted(test_dir.glob("p1_*.pddl")):
        problem_num = int(problem_file.stem.split('_')[1])
        if 5 <= problem_num <= 20:
            problems.append((domain, problem_file.name, model))
    
    # Ferry medium problems
    domain = "ferry"
    model = "ipc23lt-ferry.model"
    test_dir = goose_root / f"benchmarks/ipc23lt/{domain}/testing"
    
    for problem_file in sorted(test_dir.glob("p0_*.pddl")):
        problem_num = int(problem_file.stem.split('_')[1])
        if 5 <= problem_num <= 20:
            problems.append((domain, problem_file.name, model))
    
    for problem_file in sorted(test_dir.glob("p1_*.pddl")):
        problem_num = int(problem_file.stem.split('_')[1])
        if 5 <= problem_num <= 15:  # Ferry problems get hard quickly
            problems.append((domain, problem_file.name, model))
    
    # Miconic medium problems
    domain = "miconic"
    model = "ipc23lt-miconic.model"
    test_dir = goose_root / f"benchmarks/ipc23lt/{domain}/testing"
    
    for problem_file in sorted(test_dir.glob("p0_*.pddl")):
        problem_num = int(problem_file.stem.split('_')[1])
        if 5 <= problem_num <= 25:
            problems.append((domain, problem_file.name, model))
    
    for problem_file in sorted(test_dir.glob("p1_*.pddl")):
        problem_num = int(problem_file.stem.split('_')[1])
        if 5 <= problem_num <= 20:
            problems.append((domain, problem_file.name, model))
    
    return problems

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Get comprehensive list of medium problems
    test_cases = get_medium_problems(goose_root)
    
    print("[FAST] COMPREHENSIVE MEDIUM Problems Test")
    print("=" * 60)
    print(f"Testing {len(test_cases)} medium problems where WLGoose should excel...")
    print("Heuristics: WLGoose, h_ff, h_add")
    print("=" * 60)
    
    results = []
    timeout = 180  # 3 minutes per problem
    
    for i, (domain, problem, model) in enumerate(test_cases, 1):
        print(f"\n[{i:2d}/{len(test_cases)}]  Testing {domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  [FAIL] Skipping: files not found")
            continue
        
        # Test WLGoose
        print(f"  [WLGoose] WLGoose...", end=" ", flush=True)
        wlgoose_config = f'eager_greedy([wlgoose(model_file="pretrained_models/{model}.params")])'
        wlgoose_result = run_single_test(domain_path, problem_path, wlgoose_config, timeout)
        print("OK" if wlgoose_result['solved'] else "FAIL")
        
        # Test h_ff
        print(f"  [RUN] h_ff...", end=" ", flush=True)
        ff_config = 'eager_greedy([ff()])'
        ff_result = run_single_test(domain_path, problem_path, ff_config, timeout)
        print("OK" if ff_result['solved'] else "FAIL")
        
        # Test h_add
        print(f"  [ADD] h_add...", end=" ", flush=True)
        add_config = 'eager_greedy([add()])'
        add_result = run_single_test(domain_path, problem_path, add_config, timeout)
        print("OK" if add_result['solved'] else "FAIL")
        
        # Quick comparison
        if wlgoose_result['solved'] and ff_result['solved']:
            wl_time = wlgoose_result.get('search_time', 0)
            ff_time = ff_result.get('search_time', 0)
            if wl_time > 0 and ff_time > 0:
                speedup = ff_time / wl_time
                if speedup > 1.5:
                    print(f"     [FAST] WLGoose {speedup:.1f}x faster!")
                elif speedup < 0.7:
                    print(f"     [WARN]  h_ff {1/speedup:.1f}x faster")
            
            wl_len = wlgoose_result.get('plan_length', float('inf'))
            ff_len = ff_result.get('plan_length', float('inf'))
            if wl_len < ff_len:
                print(f"      WLGoose better plan: {wl_len} vs {ff_len} steps")
        
        # Store results
        results.append({
            'domain': domain,
            'problem': problem,
            'wlgoose': wlgoose_result,
            'h_ff': ff_result,
            'h_add': add_result
        })
    
    # Save detailed results
    results_file = goose_root / "report/results/comprehensive_medium_results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n[SAVED] Detailed results saved to {results_file}")
    
    # Comprehensive Analysis
    print(f"\n" + "="*70)
    print(" COMPREHENSIVE ANALYSIS")
    print("="*70)
    
    # Success rates
    wlgoose_solved = sum(1 for r in results if r['wlgoose']['solved'])
    ff_solved = sum(1 for r in results if r['h_ff']['solved'])
    add_solved = sum(1 for r in results if r['h_add']['solved'])
    total_problems = len(results)
    
    print(f" SUCCESS RATES:")
    print(f"  WLGoose: {wlgoose_solved:2d}/{total_problems} ({100*wlgoose_solved/total_problems:5.1f}%)")
    print(f"  h_ff:    {ff_solved:2d}/{total_problems} ({100*ff_solved/total_problems:5.1f}%)")
    print(f"  h_add:   {add_solved:2d}/{total_problems} ({100*add_solved/total_problems:5.1f}%)")
    
    # Performance analysis on solved problems
    solved_both = [r for r in results if r['wlgoose']['solved'] and r['h_ff']['solved']]
    
    if solved_both:
        print(f"\n[SPEED] PERFORMANCE COMPARISON (on {len(solved_both)} commonly solved problems):")
        
        # Speed comparison
        speedups = []
        wl_faster = 0
        ff_faster = 0
        
        for r in solved_both:
            wl_time = r['wlgoose'].get('search_time', 0)
            ff_time = r['h_ff'].get('search_time', 0)
            if wl_time > 0 and ff_time > 0:
                speedup = ff_time / wl_time
                speedups.append(speedup)
                if speedup > 1.1:
                    wl_faster += 1
                elif speedup < 0.9:
                    ff_faster += 1
        
        if speedups:
            avg_speedup = sum(speedups) / len(speedups)
            median_speedup = sorted(speedups)[len(speedups)//2]
            max_speedup = max(speedups)
            
            print(f"  Speed Analysis:")
            print(f"    Average speedup: {avg_speedup:.2f}x")
            print(f"    Median speedup:  {median_speedup:.2f}x")
            print(f"    Max speedup:     {max_speedup:.2f}x")
            print(f"    WLGoose faster:  {wl_faster}/{len(speedups)} problems")
            print(f"    h_ff faster:     {ff_faster}/{len(speedups)} problems")
        
        # Plan quality comparison
        wl_better_plans = 0
        ff_better_plans = 0
        same_plans = 0
        
        for r in solved_both:
            wl_len = r['wlgoose'].get('plan_length', float('inf'))
            ff_len = r['h_ff'].get('plan_length', float('inf'))
            if wl_len < ff_len:
                wl_better_plans += 1
            elif ff_len < wl_len:
                ff_better_plans += 1
            else:
                same_plans += 1
        
        print(f"\n PLAN QUALITY:")
        print(f"    WLGoose better: {wl_better_plans}/{len(solved_both)} problems")
        print(f"    h_ff better:    {ff_better_plans}/{len(solved_both)} problems")
        print(f"    Same quality:   {same_plans}/{len(solved_both)} problems")
        
        # Search efficiency
        efficiency_gains = []
        for r in solved_both:
            wl_exp = r['wlgoose'].get('expanded_states', 0)
            ff_exp = r['h_ff'].get('expanded_states', 0)
            if wl_exp > 0 and ff_exp > 0:
                efficiency = ff_exp / wl_exp
                efficiency_gains.append(efficiency)
        
        if efficiency_gains:
            avg_efficiency = sum(efficiency_gains) / len(efficiency_gains)
            print(f"\n SEARCH EFFICIENCY:")
            print(f"    Average efficiency gain: {avg_efficiency:.2f}x fewer expansions")
    
    # Domain-specific analysis
    print(f"\n DOMAIN-SPECIFIC RESULTS:")
    domains = set(r['domain'] for r in results)
    for domain in sorted(domains):
        domain_results = [r for r in results if r['domain'] == domain]
        domain_wl_solved = sum(1 for r in domain_results if r['wlgoose']['solved'])
        domain_ff_solved = sum(1 for r in domain_results if r['h_ff']['solved'])
        
        print(f"  {domain:12}: WLGoose {domain_wl_solved:2d}/{len(domain_results)}, "
              f"h_ff {domain_ff_solved:2d}/{len(domain_results)}")

if __name__ == "__main__":
    main()
