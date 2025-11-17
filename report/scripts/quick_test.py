#!/usr/bin/env python3
"""
Quick test script to compare WLGoose vs h_ff on a few problems
"""

import os
import sys
import subprocess
import time
import re
from pathlib import Path

def run_single_test(domain_path, problem_path, search_config, timeout=60):
    """Run a single test and return basic metrics."""
    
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
        
        # Parse basic metrics
        solved = "Solution found" in result.stdout
        plan_length = None
        search_time = None
        expanded = None
        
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
        
        return {
            "solved": solved,
            "wall_time": wall_time,
            "plan_length": plan_length,
            "search_time": search_time,
            "expanded_states": expanded,
            "exit_code": result.returncode
        }
        
    except subprocess.TimeoutExpired:
        return {
            "solved": False,
            "wall_time": timeout,
            "plan_length": None,
            "search_time": None,
            "expanded_states": None,
            "exit_code": -1
        }

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Test cases
    test_cases = [
        ("blocksworld", "p0_01.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_02.pddl", "ipc23lt-blocksworld.model"),
        ("ferry", "p0_01.pddl", "ipc23lt-ferry.model"),
        ("miconic", "p0_01.pddl", "ipc23lt-miconic.model"),
    ]
    
    print("Quick Comparison: WLGoose vs h_ff")
    print("=" * 50)
    
    for domain, problem, model in test_cases:
        print(f"\nTesting {domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  Skipping: files not found")
            continue
        
        # Test WLGoose
        wlgoose_config = f'eager_greedy([wlgoose(model_file="pretrained_models/{model}")])'
        wlgoose_result = run_single_test(domain_path, problem_path, wlgoose_config)
        
        # Test h_ff
        ff_config = 'eager_greedy([ff()])'
        ff_result = run_single_test(domain_path, problem_path, ff_config)
        
        # Compare results
        wl_time = wlgoose_result.get('search_time')
        wl_time_str = f"{wl_time:.4f}s" if wl_time is not None else "N/A"
        
        ff_time = ff_result.get('search_time')
        ff_time_str = f"{ff_time:.4f}s" if ff_time is not None else "N/A"
        
        print(f"  WLGoose: {'OK' if wlgoose_result['solved'] else 'FAIL'} "
              f"({wlgoose_result.get('plan_length', 'N/A')} steps, "
              f"{wl_time_str}, "
              f"{wlgoose_result.get('expanded_states', 'N/A')} expanded)")
        
        print(f"  h_ff:    {'OK' if ff_result['solved'] else 'FAIL'} "
              f"({ff_result.get('plan_length', 'N/A')} steps, "
              f"{ff_time_str}, "
              f"{ff_result.get('expanded_states', 'N/A')} expanded)")
        
        # Calculate speedup
        if (wlgoose_result['solved'] and ff_result['solved'] and 
            wlgoose_result.get('search_time') and ff_result.get('search_time')):
            speedup = ff_result['search_time'] / wlgoose_result['search_time']
            print(f"  Speedup: {speedup:.2f}x")
        
        # Calculate efficiency
        if (wlgoose_result['solved'] and ff_result['solved'] and 
            wlgoose_result.get('expanded_states') and ff_result.get('expanded_states')):
            efficiency = ff_result['expanded_states'] / wlgoose_result['expanded_states']
            print(f"  Search efficiency: {efficiency:.2f}x fewer expansions")

if __name__ == "__main__":
    main()
