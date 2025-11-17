#!/usr/bin/env python3
"""
Comprehensive test with extensive metrics tracking to show detailed findings
Tests WLGoose vs classical heuristics on medium problems
"""

import os
import sys
import subprocess
import time
from pathlib import Path
import json
import re

def run_single_test(domain_path, problem_path, search_config, heuristic_name, timeout=120):
    """Run a single test and return comprehensive metrics."""
    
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
    
    print(f"    {heuristic_name:12}: ", end="", flush=True)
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
        
        # Comprehensive metric parsing
        metrics = {
            "solved": "Solution found" in result.stdout,
            "wall_time": wall_time,
            "plan_length": None,
            "plan_cost": None,
            "search_time": None,
            "expanded_states": None,
            "evaluated_states": None,
            "generated_states": None,
            "reopened_states": None,
            "dead_ends": None,
            "evaluations": None,
            "peak_memory": None,
            "initial_heuristic": None,
            "exit_code": result.returncode,
            "heuristic": heuristic_name
        }
        
        # Parse all metrics from output
        for line in result.stdout.split('\n'):
            line = line.strip()
            
            # Plan metrics
            if "Plan length:" in line:
                try:
                    metrics["plan_length"] = int(line.split()[-2])
                except:
                    pass
            if "Plan cost:" in line:
                try:
                    metrics["plan_cost"] = int(line.split()[-2])
                except:
                    pass
            
            # Time metrics
            if "Search time:" in line:
                try:
                    metrics["search_time"] = float(line.split()[-1].rstrip('s'))
                except:
                    pass
            if "Total time:" in line:
                try:
                    total_time = float(line.split()[-1].rstrip('s'))
                    if metrics["search_time"] is None:
                        metrics["search_time"] = total_time
                except:
                    pass
            
            # State space metrics
            if "Expanded" in line and "state(s)" in line:
                try:
                    # Format: "[t=..., KB] Expanded 84 state(s)." - extract number after "Expanded"
                    match = re.search(r'Expanded\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["expanded_states"] = int(match.group(1))
                except:
                    pass
            if "Evaluated" in line and "state(s)" in line:
                try:
                    match = re.search(r'Evaluated\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["evaluated_states"] = int(match.group(1))
                except:
                    pass
            if "Generated" in line and "state(s)" in line:
                try:
                    match = re.search(r'Generated\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["generated_states"] = int(match.group(1))
                except:
                    pass
            if "Reopened" in line and "state(s)" in line:
                try:
                    match = re.search(r'Reopened\s+(\d+)\s+state\(s\)', line)
                    if match:
                        metrics["reopened_states"] = int(match.group(1))
                except:
                    pass
            if "Dead ends:" in line:
                try:
                    match = re.search(r'Dead ends:\s+(\d+)', line)
                    if match:
                        metrics["dead_ends"] = int(match.group(1))
                except:
                    pass
            if "Evaluations:" in line:
                try:
                    metrics["evaluations"] = int(line.split()[-1])
                except:
                    pass
            
            # Memory metrics
            if "Peak memory:" in line:
                try:
                    # Parse memory (could be in KB, MB, GB)
                    mem_str = line.split()[-2]
                    mem_val = int(mem_str)
                    metrics["peak_memory"] = mem_val  # Store in KB
                except:
                    pass
            
            # Heuristic quality metrics
            if "Initial heuristic value" in line:
                try:
                    metrics["initial_heuristic"] = int(line.split()[-1])
                except:
                    pass
        
        # Calculate derived metrics
        if metrics["expanded_states"] and metrics["evaluated_states"]:
            metrics["expansion_ratio"] = metrics["evaluated_states"] / metrics["expanded_states"] if metrics["expanded_states"] > 0 else None
        
        if metrics["generated_states"] and metrics["expanded_states"]:
            metrics["branching_factor"] = metrics["generated_states"] / metrics["expanded_states"] if metrics["expanded_states"] > 0 else None
        
        if metrics["expanded_states"] and metrics["plan_length"]:
            metrics["efficiency"] = metrics["plan_length"] / metrics["expanded_states"] if metrics["expanded_states"] > 0 else None
        
        if metrics["search_time"] and metrics["expanded_states"]:
            metrics["expansion_rate"] = metrics["expanded_states"] / metrics["search_time"] if metrics["search_time"] > 0 else None
        
        if metrics["dead_ends"] is not None and metrics["expanded_states"]:
            metrics["dead_end_ratio"] = metrics["dead_ends"] / metrics["expanded_states"] if metrics["expanded_states"] > 0 else None
        
        # Display result
        if metrics["solved"]:
            print(f"[OK] {metrics['plan_length']:3d} steps, {metrics['search_time']:7.4f}s, "
                  f"{metrics['expanded_states']:6d} expanded, {metrics['evaluated_states']:6d} evaluated")
        else:
            timeout_msg = " [TIMEOUT]" if wall_time >= timeout * 0.95 else ""
            print(f"[FAIL] FAILED ({wall_time:6.2f}s total{timeout_msg})")
        
        return metrics
        
    except subprocess.TimeoutExpired:
        wall_time = time.time() - start_time
        print(f"[FAIL] TIMEOUT ({wall_time:6.2f}s)")
        return {
            "solved": False,
            "wall_time": wall_time,
            "heuristic": heuristic_name,
            "exit_code": -1
        }

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Test first 10 medium problems
    test_cases = [
        ("blocksworld", "p0_05.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_06.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_07.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_08.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_09.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_10.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_11.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_12.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_13.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_14.pddl", "ipc23lt-blocksworld.model"),
    ]
    
    # Heuristics to test (removed h_add)
    heuristics = [
        ("WLGoose", lambda model: f'eager_greedy([wlgoose(model_file="pretrained_models/{model}.params")])'),
        ("h_ff", lambda model: 'eager_greedy([ff()])'),
        ("h_cea", lambda model: 'eager_greedy([cea()])'),
        ("h_cg", lambda model: 'eager_greedy([cg()])'),
        ("h_goalcount", lambda model: 'eager_greedy([goalcount()])'),
        ("h_max", lambda model: 'eager_greedy([max()])'),
    ]
    
    print(" COMPREHENSIVE METRICS TEST - WLGoose vs Classical Heuristics")
    print("=" * 80)
    print(f"Testing {len(test_cases)} medium problems with {len(heuristics)} heuristics")
    print("Tracking: time, plan quality, state space exploration, efficiency, memory")
    print("=" * 80)
    
    all_results = []
    timeout = 120
    
    for i, (domain, problem, model) in enumerate(test_cases, 1):
        print(f"\n[{i:2d}/{len(test_cases)}]  {domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  [FAIL] Skipping: files not found")
            continue
        
        problem_results = []
        
        # Test all heuristics
        for heur_name, heur_func in heuristics:
            config = heur_func(model)
            result = run_single_test(domain_path, problem_path, config, heur_name, timeout)
            result.update({
                'domain': domain,
                'problem': problem,
                'config': config
            })
            problem_results.append(result)
        
        all_results.extend(problem_results)
    
    # Save detailed results
    results_file = goose_root / "report/results/comprehensive_metrics_results.json"
    with open(results_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n[SAVED] Detailed results saved to {results_file}")
    
    # Comprehensive Analysis
    print(f"\n" + "="*80)
    print(" COMPREHENSIVE ANALYSIS & FINDINGS")
    print("="*80)
    
    # Group by heuristic
    by_heuristic = {}
    for result in all_results:
        heur = result['heuristic']
        if heur not in by_heuristic:
            by_heuristic[heur] = []
        by_heuristic[heur].append(result)
    
    # 1. SUCCESS RATES
    print(f"\n1.  SUCCESS RATES:")
    for heur in sorted(by_heuristic.keys()):
        results = by_heuristic[heur]
        solved = sum(1 for r in results if r.get('solved', False))
        total = len(results)
        print(f"   {heur:12}: {solved:2d}/{total} ({100*solved/total:5.1f}%)")
    
    # 2. PERFORMANCE METRICS (on solved problems)
    wlgoose_results = [r for r in by_heuristic.get('WLGoose', []) if r.get('solved', False)]
    
    if wlgoose_results:
        print(f"\n2.  PERFORMANCE METRICS (WLGoose baseline):")
        print(f"   Average search time:     {sum(r.get('search_time', 0) for r in wlgoose_results) / len(wlgoose_results):.4f}s")
        print(f"   Average plan length:     {sum(r.get('plan_length', 0) for r in wlgoose_results) / len(wlgoose_results):.1f} steps")
        print(f"   Average expanded states: {sum(r.get('expanded_states', 0) for r in wlgoose_results) / len(wlgoose_results):.1f}")
        print(f"   Average evaluated:      {sum(r.get('evaluated_states', 0) for r in wlgoose_results) / len(wlgoose_results):.1f}")
    
    # 3. COMPARATIVE ANALYSIS
    print(f"\n3.  COMPARATIVE ANALYSIS vs WLGoose:")
    
    for heur in sorted(by_heuristic.keys()):
        if heur == 'WLGoose':
            continue
        
        other_results = [r for r in by_heuristic[heur] if r.get('solved', False)]
        if not other_results:
            continue
        
        # Find common solved problems
        wlgoose_solved = {(r['domain'], r['problem']) for r in wlgoose_results}
        other_solved = {(r['domain'], r['problem']): r for r in other_results}
        common = wlgoose_solved & set(other_solved.keys())
        
        if not common:
            continue
        
        print(f"\n    vs {heur}:")
        
        # Speed comparison
        speedups = []
        for prob in common:
            wl = next(r for r in wlgoose_results if (r['domain'], r['problem']) == prob)
            other = other_solved[prob]
            wl_time = wl.get('search_time', 0)
            other_time = other.get('search_time', 0)
            if wl_time > 0 and other_time > 0:
                speedups.append(other_time / wl_time)
        
        if speedups:
            print(f"      [SPEED] Speed:        {sum(speedups)/len(speedups):.2f}x avg speedup "
                  f"(max {max(speedups):.1f}x, faster on {sum(1 for s in speedups if s > 1.1)}/{len(speedups)} problems)")
        
        # Plan quality
        plan_ratios = []
        for prob in common:
            wl = next(r for r in wlgoose_results if (r['domain'], r['problem']) == prob)
            other = other_solved[prob]
            wl_len = wl.get('plan_length', 0)
            other_len = other.get('plan_length', 0)
            if wl_len > 0 and other_len > 0:
                plan_ratios.append((other_len - wl_len) / other_len * 100)
        
        if plan_ratios:
            avg_improvement = sum(plan_ratios) / len(plan_ratios)
            better_count = sum(1 for r in plan_ratios if r > 0)
            print(f"       Plan Quality: {avg_improvement:+.1f}% avg improvement "
                  f"(better on {better_count}/{len(plan_ratios)} problems)")
        
        # Search efficiency (expanded states)
        expansion_ratios = []
        for prob in common:
            wl = next(r for r in wlgoose_results if (r['domain'], r['problem']) == prob)
            other = other_solved[prob]
            wl_exp = wl.get('expanded_states', 0)
            other_exp = other.get('expanded_states', 0)
            if wl_exp > 0 and other_exp > 0:
                expansion_ratios.append(other_exp / wl_exp)
        
        if expansion_ratios:
            print(f"       Efficiency:   {sum(expansion_ratios)/len(expansion_ratios):.2f}x fewer expansions "
                  f"(max {max(expansion_ratios):.1f}x)")
        
        # Evaluation efficiency
        eval_ratios = []
        for prob in common:
            wl = next(r for r in wlgoose_results if (r['domain'], r['problem']) == prob)
            other = other_solved[prob]
            wl_eval = wl.get('evaluated_states', 0)
            other_eval = other.get('evaluated_states', 0)
            if wl_eval > 0 and other_eval > 0:
                eval_ratios.append(other_eval / wl_eval)
        
        if eval_ratios:
            print(f"       Evaluations:  {sum(eval_ratios)/len(eval_ratios):.2f}x fewer evaluations")
    
    # 4. SEARCH EFFICIENCY METRICS
    print(f"\n4.  SEARCH EFFICIENCY METRICS:")
    
    for heur in sorted(by_heuristic.keys()):
        results = [r for r in by_heuristic[heur] if r.get('solved', False)]
        if not results:
            continue
        
        # Calculate averages
        avg_expanded = sum(r.get('expanded_states', 0) for r in results) / len(results)
        avg_evaluated = sum(r.get('evaluated_states', 0) for r in results) / len(results)
        avg_generated = sum(r.get('generated_states', 0) for r in results) / len(results)
        avg_plan_len = sum(r.get('plan_length', 0) for r in results) / len(results)
        
        # Derived metrics
        avg_branching = avg_generated / avg_expanded if avg_expanded > 0 else None
        avg_efficiency = avg_plan_len / avg_expanded if avg_expanded > 0 else None
        
        print(f"\n   {heur:12}:")
        print(f"      Expanded:  {avg_expanded:8.1f} states")
        print(f"      Evaluated: {avg_evaluated:8.1f} states")
        print(f"      Generated: {avg_generated:8.1f} states")
        if avg_branching:
            print(f"      Branching: {avg_branching:8.2f} (generated/expanded)")
        if avg_efficiency:
            print(f"      Efficiency: {avg_efficiency:8.4f} (plan_length/expanded)")
    
    # 5. KEY FINDINGS
    print(f"\n5.  KEY FINDINGS:")
    
    # Find best performing heuristic for each metric
    solved_counts = {heur: sum(1 for r in results if r.get('solved', False)) 
                     for heur, results in by_heuristic.items()}
    
    if solved_counts:
        best_success = max(solved_counts.items(), key=lambda x: x[1])
        print(f"   [OK] Best Success Rate: {best_success[0]} ({best_success[1]}/{len(test_cases)} problems)")
    
    # Average speed comparison
    speed_comparisons = {}
    for heur in by_heuristic.keys():
        if heur == 'WLGoose':
            continue
        results = [r for r in by_heuristic[heur] if r.get('solved', False)]
        if results:
            avg_time = sum(r.get('search_time', 0) for r in results) / len(results)
            speed_comparisons[heur] = avg_time
    
    if speed_comparisons and wlgoose_results:
        wl_avg_time = sum(r.get('search_time', 0) for r in wlgoose_results) / len(wlgoose_results)
        fastest_other = min(speed_comparisons.items(), key=lambda x: x[1])
        speedup = fastest_other[1] / wl_avg_time if wl_avg_time > 0 else 0
        print(f"   [SPEED] Speed Advantage: WLGoose is {speedup:.1f}x faster than {fastest_other[0]}")
    
    # Plan quality
    plan_comparisons = {}
    for heur in by_heuristic.keys():
        if heur == 'WLGoose':
            continue
        results = [r for r in by_heuristic[heur] if r.get('solved', False)]
        if results:
            avg_plan = sum(r.get('plan_length', 0) for r in results) / len(results)
            plan_comparisons[heur] = avg_plan
    
    if plan_comparisons and wlgoose_results:
        wl_avg_plan = sum(r.get('plan_length', 0) for r in wlgoose_results) / len(wlgoose_results)
        best_other = min(plan_comparisons.items(), key=lambda x: x[1])
        improvement = (best_other[1] - wl_avg_plan) / best_other[1] * 100 if best_other[1] > 0 else 0
        print(f"    Plan Quality: WLGoose finds {improvement:.1f}% shorter plans than {best_other[0]}")
    
    # Search efficiency
    exp_comparisons = {}
    for heur in by_heuristic.keys():
        if heur == 'WLGoose':
            continue
        results = [r for r in by_heuristic[heur] if r.get('solved', False)]
        if results:
            avg_exp = sum(r.get('expanded_states', 0) for r in results) / len(results)
            exp_comparisons[heur] = avg_exp
    
    if exp_comparisons and wlgoose_results:
        wl_avg_exp = sum(r.get('expanded_states', 0) for r in wlgoose_results) / len(wlgoose_results)
        most_efficient_other = min(exp_comparisons.items(), key=lambda x: x[1])
        efficiency_gain = most_efficient_other[1] / wl_avg_exp if wl_avg_exp > 0 else 0
        print(f"    Search Efficiency: WLGoose uses {efficiency_gain:.1f}x fewer expansions than {most_efficient_other[0]}")

if __name__ == "__main__":
    main()
