#!/usr/bin/env python3
"""
Focused test on first 10 medium problems with detailed timing and more heuristics
"""

import os
import sys
import subprocess
import time
import re
from pathlib import Path
import json

def run_single_test(domain_path, problem_path, search_config, heuristic_name, timeout=120):
    """Run a single test and return detailed metrics with timing."""
    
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
        
        if solved:
            print(f"[OK] {plan_length:3d} steps, {search_time:7.4f}s search, {wall_time:6.2f}s total")
        else:
            timeout_msg = " [TIMEOUT]" if wall_time >= timeout * 0.95 else ""
            print(f"[FAIL] FAILED ({wall_time:6.2f}s total{timeout_msg})")
        
        return {
            "solved": solved,
            "wall_time": wall_time,
            "plan_length": plan_length,
            "search_time": search_time,
            "expanded_states": expanded,
            "evaluated_states": evaluated,
            "exit_code": result.returncode,
            "heuristic": heuristic_name
        }
        
    except subprocess.TimeoutExpired:
        wall_time = time.time() - start_time
        print(f"[TIMEOUT] TIMEOUT ({wall_time:6.2f}s)")
        return {
            "solved": False,
            "wall_time": wall_time,
            "plan_length": None,
            "search_time": None,
            "expanded_states": None,
            "evaluated_states": None,
            "exit_code": -1,
            "heuristic": heuristic_name
        }

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Test first 10 medium problems from each domain
    test_cases = [
        # Blocksworld medium problems (p0_05 to p0_14)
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
    
    # Comprehensive heuristic comparison
    heuristics = [
        ("WLGoose", lambda model: f'eager_greedy([wlgoose(model_file="pretrained_models/{model}.params")])'),
        ("h_ff", lambda model: 'eager_greedy([ff()])'),
        ("h_add", lambda model: 'eager_greedy([add()])'),
        ("h_max", lambda model: 'eager_greedy([max()])'),
        ("h_cea", lambda model: 'eager_greedy([cea()])'),
        ("h_cg", lambda model: 'eager_greedy([cg()])'),
        ("h_goalcount", lambda model: 'eager_greedy([goalcount()])'),
    ]
    
    print("FOCUSED MEDIUM Problems Test - First 10 Problems")
    print("=" * 80)
    print(f"Testing {len(test_cases)} problems with {len(heuristics)} heuristics")
    print("Detailed timing and comprehensive heuristic comparison")
    print("=" * 80)
    
    all_results = []
    timeout = 120  # 2 minutes per problem
    
    for i, (domain, problem, model) in enumerate(test_cases, 1):
        print(f"\n[{i:2d}/{len(test_cases)}] Testing {domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  [SKIP] Skipping: files not found")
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
        
        # Quick analysis for this problem
        solved_results = [r for r in problem_results if r['solved']]
        if len(solved_results) >= 2:
            print(f"\n    Quick Analysis:")
            
            # Find WLGoose result
            wlgoose_result = next((r for r in solved_results if r['heuristic'] == 'WLGoose'), None)
            
            if wlgoose_result:
                wl_time = wlgoose_result.get('search_time', 0)
                wl_steps = wlgoose_result.get('plan_length', 0)
                
                # Compare with others
                for result in solved_results:
                    if result['heuristic'] == 'WLGoose':
                        continue
                    
                    other_time = result.get('search_time', 0)
                    other_steps = result.get('plan_length', 0)
                    
                    if wl_time > 0 and other_time > 0:
                        speedup = other_time / wl_time
                        if speedup > 1.5:
                            print(f"      [FAST] WLGoose {speedup:.1f}x faster than {result['heuristic']}")
                        elif speedup < 0.7:
                            print(f"      [SLOW] {result['heuristic']} {1/speedup:.1f}x faster than WLGoose")
                    
                    if wl_steps > 0 and other_steps > 0 and wl_steps < other_steps:
                        improvement = (other_steps - wl_steps) / other_steps * 100
                        print(f"      [BETTER] WLGoose {improvement:.1f}% better plan than {result['heuristic']} ({wl_steps} vs {other_steps})")
    
    # Save detailed results
    results_file = goose_root / "report/results/focused_medium_results.json"
    with open(results_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n[SAVED] Detailed results saved to {results_file}")
    
    # Comprehensive Analysis
    print(f"\n" + "="*80)
    print("COMPREHENSIVE ANALYSIS - FIRST 10 MEDIUM PROBLEMS")
    print("="*80)
    
    # Group results by heuristic
    by_heuristic = {}
    for result in all_results:
        heur = result['heuristic']
        if heur not in by_heuristic:
            by_heuristic[heur] = []
        by_heuristic[heur].append(result)
    
    # Success rates
    print(f"SUCCESS RATES:")
    for heur in sorted(by_heuristic.keys()):
        results = by_heuristic[heur]
        solved = sum(1 for r in results if r['solved'])
        total = len(results)
        print(f"  {heur:12}: {solved:2d}/{total} ({100*solved/total:5.1f}%)")
    
    # Performance comparison (only on commonly solved problems)
    wlgoose_results = by_heuristic.get('WLGoose', [])
    wlgoose_solved_problems = {(r['domain'], r['problem']) for r in wlgoose_results if r['solved']}
    
    print(f"\nPERFORMANCE COMPARISON:")
    print(f"   (Analysis on {len(wlgoose_solved_problems)} problems solved by WLGoose)")
    
    for heur in sorted(by_heuristic.keys()):
        if heur == 'WLGoose':
            continue
            
        # Find commonly solved problems
        other_results = by_heuristic[heur]
        other_solved = {(r['domain'], r['problem']): r for r in other_results if r['solved']}
        
        common_problems = wlgoose_solved_problems & set(other_solved.keys())
        
        if not common_problems:
            continue
        
        # Calculate statistics
        speedups = []
        plan_improvements = []
        wl_faster_count = 0
        
        for prob in common_problems:
            wl_result = next(r for r in wlgoose_results if (r['domain'], r['problem']) == prob and r['solved'])
            other_result = other_solved[prob]
            
            wl_time = wl_result.get('search_time', 0)
            other_time = other_result.get('search_time', 0)
            
            if wl_time > 0 and other_time > 0:
                speedup = other_time / wl_time
                speedups.append(speedup)
                if speedup > 1.1:
                    wl_faster_count += 1
            
            wl_steps = wl_result.get('plan_length', 0)
            other_steps = other_result.get('plan_length', 0)
            
            if wl_steps > 0 and other_steps > 0:
                improvement = (other_steps - wl_steps) / other_steps
                plan_improvements.append(improvement)
        
        if speedups:
            avg_speedup = sum(speedups) / len(speedups)
            max_speedup = max(speedups)
            print(f"  vs {heur:10}: {avg_speedup:6.2f}x avg speedup, {max_speedup:6.1f}x max, faster on {wl_faster_count}/{len(speedups)} problems")
        
        if plan_improvements:
            avg_improvement = sum(plan_improvements) / len(plan_improvements) * 100
            better_count = sum(1 for imp in plan_improvements if imp > 0)
            print(f"                 {avg_improvement:6.1f}% avg plan improvement, better on {better_count}/{len(plan_improvements)} problems")
    
    # Timing breakdown
    print(f"\nAVERAGE TIMING BREAKDOWN (solved problems only):")
    for heur in sorted(by_heuristic.keys()):
        results = [r for r in by_heuristic[heur] if r['solved']]
        if results:
            avg_search = sum(r.get('search_time', 0) for r in results) / len(results)
            avg_wall = sum(r.get('wall_time', 0) for r in results) / len(results)
            print(f"  {heur:12}: {avg_search:8.4f}s avg search, {avg_wall:6.2f}s avg total")

if __name__ == "__main__":
    main()
