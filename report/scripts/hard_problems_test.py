#!/usr/bin/env python3
"""
Test WLGoose vs classical heuristics on HARD problems where learned heuristics should excel
"""

import os
import sys
import subprocess
import time
import re
from pathlib import Path
import json

def run_single_test(domain_path, problem_path, search_config, timeout=300):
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
        generated = None
        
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
            elif "Generated" in line and "state(s)" in line:
                try:
                    match = re.search(r'Generated\s+(\d+)\s+state\(s\)', line)
                    if match:
                        generated = int(match.group(1))
                except:
                    pass
        
        return {
            "solved": solved,
            "wall_time": wall_time,
            "plan_length": plan_length,
            "search_time": search_time,
            "expanded_states": expanded,
            "evaluated_states": evaluated,
            "generated_states": generated,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
    except subprocess.TimeoutExpired:
        return {
            "solved": False,
            "wall_time": timeout,
            "plan_length": None,
            "search_time": None,
            "expanded_states": None,
            "evaluated_states": None,
            "generated_states": None,
            "exit_code": -1,
            "stdout": "",
            "stderr": "TIMEOUT"
        }

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Test MEDIUM problems where learned heuristics should show advantages
    medium_test_cases = [
        # Medium blocksworld problems
        ("blocksworld", "p0_10.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_15.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p1_10.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p1_15.pddl", "ipc23lt-blocksworld.model"),
        
        # Medium ferry problems
        ("ferry", "p0_10.pddl", "ipc23lt-ferry.model"),
        ("ferry", "p1_10.pddl", "ipc23lt-ferry.model"),
        
        # Medium miconic problems  
        ("miconic", "p0_10.pddl", "ipc23lt-miconic.model"),
        ("miconic", "p1_10.pddl", "ipc23lt-miconic.model"),
    ]
    
    print("MEDIUM Problems Test: WLGoose vs Classical Heuristics")
    print("=" * 60)
    print("Testing on medium-sized problems where learned heuristics should show advantages...")
    
    results = []
    timeout = 300  # 5 minutes per problem
    
    for domain, problem, model in medium_test_cases:
        print(f"\nTesting {domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  [SKIP] Skipping: files not found")
            continue
        
        # Test WLGoose
        print(f"  [WLGoose] Running WLGoose...")
        wlgoose_config = f'eager_greedy([wlgoose(model_file="pretrained_models/{model}.params")])'
        wlgoose_result = run_single_test(domain_path, problem_path, wlgoose_config, timeout)
        
        # Test h_ff (baseline)
        print(f"  [h_ff] Running h_ff...")
        ff_config = 'eager_greedy([ff()])'
        ff_result = run_single_test(domain_path, problem_path, ff_config, timeout)
        
        # Test h_add (another baseline)
        print(f"  [h_add] Running h_add...")
        add_config = 'eager_greedy([add()])'
        add_result = run_single_test(domain_path, problem_path, add_config, timeout)
        
        # Compare results
        print(f"\n  Results for {domain}/{problem}:")
        
        def format_result(name, result):
            if result['solved']:
                return (f"  {name:10}: [OK] SOLVED "
                       f"({result.get('plan_length', 'N/A')} steps, "
                       f"{result.get('search_time', 0):.4f}s search, "
                       f"{result.get('wall_time', 0):.3f}s total, "
                       f"{result.get('expanded_states', 'N/A')} expanded)")
            else:
                timeout_msg = " [TIMEOUT]" if result.get('stderr') == 'TIMEOUT' else ""
                return (f"  {name:10}: [FAIL] FAILED "
                       f"({result.get('wall_time', 0):.3f}s total{timeout_msg})")
        
        print(format_result("WLGoose", wlgoose_result))
        print(format_result("h_ff", ff_result))
        print(format_result("h_add", add_result))
        
        # Calculate advantages
        if wlgoose_result['solved'] and ff_result['solved']:
            if (wlgoose_result.get('search_time', float('inf')) < 
                ff_result.get('search_time', float('inf'))):
                speedup = ff_result['search_time'] / wlgoose_result['search_time']
                print(f"  [SPEEDUP] WLGoose SPEEDUP: {speedup:.2f}x faster than h_ff!")
            
            if (wlgoose_result.get('expanded_states', float('inf')) < 
                ff_result.get('expanded_states', float('inf'))):
                efficiency = ff_result['expanded_states'] / wlgoose_result['expanded_states']
                print(f"  [EFFICIENT] WLGoose EFFICIENCY: {efficiency:.2f}x fewer expansions than h_ff!")
        
        elif wlgoose_result['solved'] and not ff_result['solved']:
            print(f"  [WIN] WLGoose SOLVED while h_ff FAILED!")
        
        elif not wlgoose_result['solved'] and ff_result['solved']:
            print(f"  [WARN] h_ff solved while WLGoose failed")
        
        # Store results
        results.append({
            'domain': domain,
            'problem': problem,
            'wlgoose': wlgoose_result,
            'h_ff': ff_result,
            'h_add': add_result
        })
    
    # Save detailed results
    results_file = goose_root / "report/results/medium_problems_results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n[SAVED] Detailed results saved to {results_file}")
    
    # Summary
    print(f"\n" + "="*60)
    print("MEDIUM PROBLEMS SUMMARY")
    print("="*60)
    
    wlgoose_solved = sum(1 for r in results if r['wlgoose']['solved'])
    ff_solved = sum(1 for r in results if r['h_ff']['solved'])
    total_problems = len(results)
    
    print(f"Problems tested: {total_problems}")
    print(f"WLGoose solved: {wlgoose_solved}/{total_problems} ({100*wlgoose_solved/total_problems:.1f}%)")
    print(f"h_ff solved: {ff_solved}/{total_problems} ({100*ff_solved/total_problems:.1f}%)")
    
    # Calculate average speedups on solved problems
    speedups = []
    efficiency_gains = []
    
    for r in results:
        if r['wlgoose']['solved'] and r['h_ff']['solved']:
            wl_time = r['wlgoose'].get('search_time', 0)
            ff_time = r['h_ff'].get('search_time', 0)
            if wl_time > 0 and ff_time > 0:
                speedups.append(ff_time / wl_time)
            
            wl_exp = r['wlgoose'].get('expanded_states', 0)
            ff_exp = r['h_ff'].get('expanded_states', 0)
            if wl_exp > 0 and ff_exp > 0:
                efficiency_gains.append(ff_exp / wl_exp)
    
    if speedups:
        avg_speedup = sum(speedups) / len(speedups)
        print(f"Average speedup: {avg_speedup:.2f}x")
    
    if efficiency_gains:
        avg_efficiency = sum(efficiency_gains) / len(efficiency_gains)
        print(f"Average efficiency gain: {avg_efficiency:.2f}x fewer expansions")

if __name__ == "__main__":
    main()
