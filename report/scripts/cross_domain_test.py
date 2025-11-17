#!/usr/bin/env python3
"""
Cross-Domain Generalization Test
Test models trained on one domain on different domains to evaluate generalization
"""

import os
import sys
import subprocess
import time
import re
from pathlib import Path
import json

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
    
    print(f"    {heuristic_name:20}: ", end="", flush=True)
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
        
        # Parse metrics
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
            print(f"[OK] {plan_length:3d} steps, {search_time:7.4f}s, {expanded:6d} expanded")
        else:
            timeout_msg = " [TIMEOUT]" if wall_time >= timeout * 0.95 else ""
            print(f"[FAIL] FAILED ({wall_time:6.2f}s{timeout_msg})")
        
        return {
            "solved": solved,
            "wall_time": wall_time,
            "plan_length": plan_length,
            "search_time": search_time,
            "expanded_states": expanded,
            "evaluated_states": evaluated,
            "heuristic": heuristic_name
        }
        
    except subprocess.TimeoutExpired:
        wall_time = time.time() - start_time
        print(f"[FAIL] TIMEOUT ({wall_time:6.2f}s)")
        return {
            "solved": False,
            "wall_time": wall_time,
            "heuristic": heuristic_name
        }

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Test cross-domain scenarios
    # Format: (test_domain, test_problem, trained_model_domain, model_file)
    cross_domain_tests = [
        # Test blocksworld model on ferry problems
        ("ferry", "p0_05.pddl", "blocksworld", "ipc23lt-blocksworld.model"),
        ("ferry", "p0_10.pddl", "blocksworld", "ipc23lt-blocksworld.model"),
        ("ferry", "p0_15.pddl", "blocksworld", "ipc23lt-blocksworld.model"),
        
        # Test blocksworld model on miconic problems
        ("miconic", "p0_05.pddl", "blocksworld", "ipc23lt-blocksworld.model"),
        ("miconic", "p0_10.pddl", "blocksworld", "ipc23lt-blocksworld.model"),
        ("miconic", "p0_15.pddl", "blocksworld", "ipc23lt-blocksworld.model"),
        
        # Test ferry model on blocksworld problems
        ("blocksworld", "p0_05.pddl", "ferry", "ipc23lt-ferry.model"),
        ("blocksworld", "p0_10.pddl", "ferry", "ipc23lt-ferry.model"),
        ("blocksworld", "p0_15.pddl", "ferry", "ipc23lt-ferry.model"),
        
        # Test ferry model on miconic problems
        ("miconic", "p0_05.pddl", "ferry", "ipc23lt-ferry.model"),
        ("miconic", "p0_10.pddl", "ferry", "ipc23lt-ferry.model"),
        
        # Test miconic model on blocksworld problems
        ("blocksworld", "p0_05.pddl", "miconic", "ipc23lt-miconic.model"),
        ("blocksworld", "p0_10.pddl", "miconic", "ipc23lt-miconic.model"),
        
        # Test miconic model on ferry problems
        ("ferry", "p0_05.pddl", "miconic", "ipc23lt-miconic.model"),
        ("ferry", "p0_10.pddl", "miconic", "ipc23lt-miconic.model"),
    ]
    
    print(" CROSS-DOMAIN GENERALIZATION TEST")
    print("=" * 80)
    print("Testing models trained on one domain on different domains")
    print("This evaluates the generalization capability of learned heuristics")
    print("=" * 80)
    
    all_results = []
    timeout = 120
    
    for i, (test_domain, problem, trained_domain, model_file) in enumerate(cross_domain_tests, 1):
        print(f"\n[{i:2d}/{len(cross_domain_tests)}]  Testing {trained_domain} model on {test_domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{test_domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{test_domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  [FAIL] Skipping: files not found")
            continue
        
        # Test with cross-domain model
        cross_config = f'eager_greedy([wlgoose(model_file="pretrained_models/{model_file}.params")])'
        cross_result = run_single_test(domain_path, problem_path, cross_config, 
                                      f"WLGoose({trained_domain})", timeout)
        cross_result.update({
            'test_domain': test_domain,
            'trained_domain': trained_domain,
            'problem': problem,
            'cross_domain': True
        })
        
        # Test with correct domain model (baseline)
        correct_model = f"ipc23lt-{test_domain}.model"
        correct_config = f'eager_greedy([wlgoose(model_file="pretrained_models/{correct_model}.params")])'
        correct_result = run_single_test(domain_path, problem_path, correct_config,
                                        f"WLGoose({test_domain})", timeout)
        correct_result.update({
            'test_domain': test_domain,
            'trained_domain': test_domain,
            'problem': problem,
            'cross_domain': False
        })
        
        # Test with h_ff for comparison
        ff_config = 'eager_greedy([ff()])'
        ff_result = run_single_test(domain_path, problem_path, ff_config, "h_ff", timeout)
        ff_result.update({
            'test_domain': test_domain,
            'trained_domain': 'classical',
            'problem': problem,
            'cross_domain': False
        })
        
        # Compare results
        if cross_result['solved'] and correct_result['solved']:
            cross_time = cross_result.get('search_time', 0)
            correct_time = correct_result.get('search_time', 0)
            if cross_time > 0 and correct_time > 0:
                ratio = cross_time / correct_time
                if ratio > 1.5:
                    print(f"      [WARN]  Cross-domain {ratio:.1f}x slower than domain-specific")
                elif ratio < 0.7:
                    print(f"       Cross-domain {1/ratio:.1f}x faster than domain-specific!")
                else:
                    print(f"      OK Similar performance ({ratio:.2f}x)")
        
        all_results.extend([cross_result, correct_result, ff_result])
    
    # Save results
    results_file = goose_root / "report/results/cross_domain_results.json"
    with open(results_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n[SAVED] Results saved to {results_file}")
    
    # Analysis
    print(f"\n" + "="*80)
    print(" CROSS-DOMAIN GENERALIZATION ANALYSIS")
    print("="*80)
    
    # Group results
    cross_domain_results = [r for r in all_results if r.get('cross_domain', False)]
    domain_specific_results = [r for r in all_results if not r.get('cross_domain', False) and r.get('heuristic', '').startswith('WLGoose')]
    ff_results = [r for r in all_results if r.get('heuristic') == 'h_ff']
    
    # Success rates
    print(f"\n1.  SUCCESS RATES:")
    cross_solved = sum(1 for r in cross_domain_results if r.get('solved', False))
    domain_solved = sum(1 for r in domain_specific_results if r.get('solved', False))
    ff_solved = sum(1 for r in ff_results if r.get('solved', False))
    
    print(f"   Cross-domain WLGoose: {cross_solved}/{len(cross_domain_results)} ({100*cross_solved/len(cross_domain_results):.1f}%)")
    print(f"   Domain-specific WLGoose: {domain_solved}/{len(domain_specific_results)} ({100*domain_solved/len(domain_specific_results):.1f}%)")
    print(f"   h_ff (baseline): {ff_solved}/{len(ff_results)} ({100*ff_solved/len(ff_results):.1f}%)")
    
    # Performance comparison
    print(f"\n2.  PERFORMANCE COMPARISON:")
    
    # Compare cross-domain vs domain-specific
    common_problems = {}
    for r in cross_domain_results:
        if r.get('solved', False):
            key = (r['test_domain'], r['problem'])
            if key not in common_problems:
                common_problems[key] = {}
            common_problems[key]['cross'] = r
    
    for r in domain_specific_results:
        if r.get('solved', False):
            key = (r['test_domain'], r['problem'])
            if key in common_problems:
                common_problems[key]['domain'] = r
    
    if common_problems:
        time_ratios = []
        plan_ratios = []
        
        for key, results in common_problems.items():
            if 'cross' in results and 'domain' in results:
                cross = results['cross']
                domain = results['domain']
                
                cross_time = cross.get('search_time', 0)
                domain_time = domain.get('search_time', 0)
                if cross_time > 0 and domain_time > 0:
                    time_ratios.append(cross_time / domain_time)
                
                cross_plan = cross.get('plan_length', 0)
                domain_plan = domain.get('plan_length', 0)
                if cross_plan > 0 and domain_plan > 0:
                    plan_ratios.append(cross_plan / domain_plan)
        
        if time_ratios:
            avg_ratio = sum(time_ratios) / len(time_ratios)
            print(f"   Cross-domain vs Domain-specific:")
            print(f"      Speed: {avg_ratio:.2f}x (1.0 = same, >1.0 = slower)")
            if avg_ratio < 1.5:
                print(f"      [OK] Good generalization! Cross-domain performs similarly")
            elif avg_ratio < 3.0:
                print(f"      [WARN]  Moderate degradation in cross-domain setting")
            else:
                print(f"      [FAIL] Significant degradation - domain-specific training needed")
        
        if plan_ratios:
            avg_plan_ratio = sum(plan_ratios) / len(plan_ratios)
            print(f"      Plan Quality: {avg_plan_ratio:.2f}x (1.0 = same, >1.0 = longer plans)")
    
    # Compare cross-domain vs h_ff
    cross_vs_ff = {}
    for r in cross_domain_results:
        if r.get('solved', False):
            key = (r['test_domain'], r['problem'])
            cross_vs_ff[key] = {'cross': r}
    
    for r in ff_results:
        if r.get('solved', False):
            key = (r['test_domain'], r['problem'])
            if key in cross_vs_ff:
                cross_vs_ff[key]['ff'] = r
    
    if cross_vs_ff:
        speedups = []
        for key, results in cross_vs_ff.items():
            if 'cross' in results and 'ff' in results:
                cross = results['cross']
                ff = results['ff']
                cross_time = cross.get('search_time', 0)
                ff_time = ff.get('search_time', 0)
                if cross_time > 0 and ff_time > 0:
                    speedups.append(ff_time / cross_time)
        
        if speedups:
            avg_speedup = sum(speedups) / len(speedups)
            print(f"\n   Cross-domain WLGoose vs h_ff:")
            print(f"      Speed: {avg_speedup:.2f}x speedup")
            if avg_speedup > 1.5:
                print(f"      [OK] Cross-domain model still outperforms classical heuristic!")
    
    # Domain-specific analysis
    print(f"\n3.  DOMAIN-SPECIFIC FINDINGS:")
    
    domain_transfers = {}
    for r in cross_domain_results:
        if r.get('solved', False):
            transfer = f"{r['trained_domain']}→{r['test_domain']}"
            if transfer not in domain_transfers:
                domain_transfers[transfer] = []
            domain_transfers[transfer].append(r)
    
    for transfer, results in sorted(domain_transfers.items()):
        solved = sum(1 for r in results if r.get('solved', False))
        avg_time = sum(r.get('search_time', 0) for r in results if r.get('solved', False)) / max(solved, 1)
        print(f"   {transfer:20}: {solved}/{len(results)} solved, {avg_time:.4f}s avg")
    
    # Key insights
    print(f"\n4.  KEY INSIGHTS:")
    
    if cross_solved >= domain_solved * 0.8:
        print(f"   [OK] Strong generalization: Cross-domain models solve {100*cross_solved/len(cross_domain_results):.1f}% of problems")
    elif cross_solved >= domain_solved * 0.5:
        print(f"   [WARN]  Moderate generalization: Some domain-specific knowledge needed")
    else:
        print(f"   [FAIL] Weak generalization: Domain-specific training recommended")
        print(f"      Cross-domain models failed on all {len(cross_domain_results)} test cases")
        print(f"      This indicates learned heuristics capture domain-specific structure")
    
    if 'time_ratios' in locals() and time_ratios and sum(time_ratios) / len(time_ratios) < 2.0:
        print(f"   [OK] Cross-domain performance is acceptable (within 2x of domain-specific)")
    
    if 'speedups' in locals() and speedups and sum(speedups) / len(speedups) > 1.5:
        print(f"   [OK] Cross-domain models still outperform classical heuristics")
    
    print(f"\n5.  CONCLUSION:")
    if cross_solved == 0:
        print(f"    Models are highly domain-specific - they learn domain structure")
        print(f"    Use domain-specific models for best performance")
        print(f"    This is expected: WL features capture domain-specific patterns")
    else:
        print(f"    Some cross-domain generalization observed")
        print(f"    {cross_solved}/{len(cross_domain_results)} problems solved with cross-domain models")

if __name__ == "__main__":
    main()
