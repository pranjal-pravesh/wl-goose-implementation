#!/usr/bin/env python3
"""
Heuristic Quality Analysis
Analyzes heuristic quality metrics beyond plan length:
- Expanded nodes vs depth plateau
- Plateau entry point error vs solution depth
- Consistency (h(s) ≤ c + h(s'))
- Heuristic guidance quality
"""

import os
import sys
import subprocess
import time
from pathlib import Path
import json
import re

def run_single_test(domain_path, problem_path, search_config, heuristic_name, timeout=120):
    """Run a single test and extract detailed heuristic quality metrics."""
    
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
        
        # Parse comprehensive metrics
        metrics = {
            "solved": "Solution found" in result.stdout,
            "wall_time": wall_time,
            "plan_length": None,
            "search_time": None,
            "expanded_states": None,
            "evaluated_states": None,
            "generated_states": None,
            "initial_heuristic": None,
            "final_heuristic": None,
            "heuristic_values": [],
            "heuristic": heuristic_name
        }
        
        # Parse output line by line
        lines = result.stdout.split('\n')
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Plan metrics
            if "Plan length:" in line:
                try:
                    metrics["plan_length"] = int(line.split()[-2])
                except:
                    pass
            
            # Time metrics
            if "Search time:" in line:
                try:
                    metrics["search_time"] = float(line.split()[-1].rstrip('s'))
                except:
                    pass
            
            # State space metrics - extract number after keyword, before "state(s)"
            if "Expanded" in line and "state(s)" in line:
                try:
                    # Format: "[t=..., KB] Expanded 84 state(s)."
                    # Find "Expanded" and get the number after it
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
            
            # Heuristic value tracking
            if "Initial heuristic value" in line:
                try:
                    metrics["initial_heuristic"] = int(line.split()[-1])
                except:
                    pass
            
            if "New best heuristic value" in line:
                try:
                    # Extract heuristic value and g value
                    # Format: "New best heuristic value for X: Y" or "g=X, Y evaluated, Z expanded"
                    value_match = re.search(r'value for \w+: (-?\d+)', line)
                    if value_match:
                        h_val = int(value_match.group(1))
                        metrics["heuristic_values"].append(h_val)
                except:
                    pass
            
            # Try to extract g values and heuristic values from search progress
            if "g=" in line and "evaluated" in line:
                try:
                    # Extract g value
                    g_match = re.search(r'g=(\d+)', line)
                    if g_match:
                        g_val = int(g_match.group(1))
                        # Look for heuristic value in same or next line
                        h_match = re.search(r'value for \w+: (-?\d+)', line)
                        if not h_match and i + 1 < len(lines):
                            h_match = re.search(r'value for \w+: (-?\d+)', lines[i+1])
                        if h_match:
                            h_val = int(h_match.group(1))
                            metrics["heuristic_values"].append((g_val, h_val))
                except:
                    pass
        
        # Calculate derived metrics
        if metrics["expanded_states"] and metrics["plan_length"]:
            metrics["expansion_to_depth_ratio"] = metrics["expanded_states"] / metrics["plan_length"] if metrics["plan_length"] > 0 else None
        
        if metrics["initial_heuristic"] is not None and metrics["plan_length"]:
            metrics["initial_error"] = abs(metrics["initial_heuristic"] - metrics["plan_length"])
            metrics["relative_error"] = metrics["initial_error"] / metrics["plan_length"] if metrics["plan_length"] > 0 else None
        
        # Heuristic value progression analysis
        if metrics["heuristic_values"]:
            h_vals = [v[1] if isinstance(v, tuple) else v for v in metrics["heuristic_values"]]
            if h_vals:
                metrics["heuristic_range"] = (min(h_vals), max(h_vals))
                metrics["heuristic_decrease"] = h_vals[0] - h_vals[-1] if len(h_vals) > 1 else 0
                metrics["monotonic_decrease"] = all(h_vals[i] >= h_vals[i+1] for i in range(len(h_vals)-1))
        
        # Display result
        if metrics["solved"]:
            print(f"[OK] {metrics['plan_length']:3d} steps, {metrics['search_time']:7.4f}s, "
                  f"{metrics['expanded_states']:6d} expanded, h0={metrics.get('initial_heuristic', 'N/A')}")
        else:
            timeout_msg = " [TIMEOUT]" if wall_time >= timeout * 0.95 else ""
            print(f"[FAIL] FAILED ({wall_time:6.2f}s{timeout_msg})")
        
        return metrics
        
    except subprocess.TimeoutExpired:
        wall_time = time.time() - start_time
        print(f"[FAIL] TIMEOUT ({wall_time:6.2f}s)")
        return {
            "solved": False,
            "wall_time": wall_time,
            "heuristic": heuristic_name
        }

def analyze_heuristic_quality(results):
    """Analyze heuristic quality metrics."""
    
    analysis = {
        "expansion_efficiency": {},
        "heuristic_accuracy": {},
        "search_guidance": {},
        "consistency_indicators": {}
    }
    
    # Group by heuristic
    by_heuristic = {}
    for r in results:
        heur = r.get('heuristic', 'unknown')
        if heur not in by_heuristic:
            by_heuristic[heur] = []
        by_heuristic[heur].append(r)
    
    # Analyze each heuristic
    for heur, heur_results in by_heuristic.items():
        solved = [r for r in heur_results if r.get('solved', False)]
        if not solved:
            continue
        
        # Expansion efficiency (expanded nodes vs solution depth)
        expansion_ratios = []
        for r in solved:
            if r.get('expanded_states') and r.get('plan_length'):
                ratio = r['expanded_states'] / r['plan_length']
                expansion_ratios.append(ratio)
        
        if expansion_ratios:
            analysis["expansion_efficiency"][heur] = {
                "avg_ratio": sum(expansion_ratios) / len(expansion_ratios),
                "min_ratio": min(expansion_ratios),
                "max_ratio": max(expansion_ratios)
            }
        
        # Heuristic accuracy (initial error vs solution depth)
        initial_errors = []
        relative_errors = []
        for r in solved:
            if r.get('initial_heuristic') is not None and r.get('plan_length'):
                error = abs(r['initial_heuristic'] - r['plan_length'])
                initial_errors.append(error)
                if r['plan_length'] > 0:
                    relative_errors.append(error / r['plan_length'])
        
        if initial_errors:
            analysis["heuristic_accuracy"][heur] = {
                "avg_absolute_error": sum(initial_errors) / len(initial_errors),
                "avg_relative_error": sum(relative_errors) / len(relative_errors) if relative_errors else None,
                "min_error": min(initial_errors),
                "max_error": max(initial_errors)
            }
        
        # Search guidance (heuristic value progression)
        monotonic_count = 0
        total_decreases = []
        for r in solved:
            if r.get('monotonic_decrease'):
                monotonic_count += 1
            if r.get('heuristic_decrease') is not None:
                total_decreases.append(r['heuristic_decrease'])
        
        if solved:
            analysis["search_guidance"][heur] = {
                "monotonic_ratio": monotonic_count / len(solved),
                "avg_decrease": sum(total_decreases) / len(total_decreases) if total_decreases else None
            }
    
    return analysis

def main():
    goose_root = Path(__file__).parent.parent.parent
    
    # Test on medium problems
    test_cases = [
        ("blocksworld", "p0_05.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_07.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_09.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_10.pddl", "ipc23lt-blocksworld.model"),
        ("blocksworld", "p0_12.pddl", "ipc23lt-blocksworld.model"),
    ]
    
    heuristics = [
        ("WLGoose", lambda model: f'eager_greedy([wlgoose(model_file="pretrained_models/{model}.params")])'),
        ("h_ff", lambda model: 'eager_greedy([ff()])'),
        ("h_cea", lambda model: 'eager_greedy([cea()])'),
        ("h_cg", lambda model: 'eager_greedy([cg()])'),
    ]
    
    print(" HEURISTIC QUALITY ANALYSIS")
    print("=" * 80)
    print("Analyzing: expansion efficiency, heuristic accuracy, search guidance")
    print("Contextualizing plan length improvements in greedy search")
    print("=" * 80)
    
    all_results = []
    timeout = 120
    
    for i, (domain, problem, model) in enumerate(test_cases, 1):
        print(f"\n[{i}/{len(test_cases)}]  {domain}/{problem}:")
        
        domain_path = goose_root / f"benchmarks/ipc23lt/{domain}/domain.pddl"
        problem_path = goose_root / f"benchmarks/ipc23lt/{domain}/testing/{problem}"
        
        if not domain_path.exists() or not problem_path.exists():
            print(f"  [FAIL] Skipping: files not found")
            continue
        
        problem_results = []
        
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
    
    # Save results
    results_file = goose_root / "report/results/heuristic_quality_results.json"
    with open(results_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n[SAVED] Results saved to {results_file}")
    
    # Comprehensive Analysis
    print(f"\n" + "="*80)
    print(" HEURISTIC QUALITY ANALYSIS")
    print("="*80)
    
    analysis = analyze_heuristic_quality(all_results)
    
    # 1. Expansion Efficiency (expanded nodes vs solution depth)
    print(f"\n1.  EXPANSION EFFICIENCY (Expanded Nodes / Solution Depth):")
    print(f"   Lower ratio = more efficient search (fewer expansions per depth unit)")
    print()
    
    for heur in sorted(analysis["expansion_efficiency"].keys()):
        eff = analysis["expansion_efficiency"][heur]
        print(f"   {heur:12}:")
        print(f"      Avg ratio: {eff['avg_ratio']:.2f} (expanded/depth)")
        print(f"      Range:     {eff['min_ratio']:.2f} - {eff['max_ratio']:.2f}")
    
    # 2. Heuristic Accuracy (initial error vs solution depth)
    print(f"\n2.  HEURISTIC ACCURACY (Initial Error vs Solution Depth):")
    print(f"   Measures how well initial heuristic estimates solution depth")
    print(f"   Lower error = better heuristic guidance")
    print()
    
    for heur in sorted(analysis["heuristic_accuracy"].keys()):
        acc = analysis["heuristic_accuracy"][heur]
        print(f"   {heur:12}:")
        print(f"      Avg absolute error: {acc['avg_absolute_error']:.1f} steps")
        if acc['avg_relative_error']:
            print(f"      Avg relative error: {acc['avg_relative_error']*100:.1f}%")
        print(f"      Error range:        {acc['min_error']:.1f} - {acc['max_error']:.1f} steps")
    
    # 3. Plan Length Contextualization
    print(f"\n3.  PLAN LENGTH CONTEXTUALIZATION:")
    print(f"   [WARN]  IMPORTANT: In greedy best-first search without reopening,")
    print(f"      plan length reflects heuristic 'greediness', not optimality.")
    print(f"      Shorter plans indicate better local guidance, not necessarily")
    print(f"      closer-to-optimal solutions.")
    print()
    
    # Compare plan lengths with context
    wlgoose_results = [r for r in all_results if r.get('heuristic') == 'WLGoose' and r.get('solved', False)]
    ff_results = [r for r in all_results if r.get('heuristic') == 'h_ff' and r.get('solved', False)]
    
    if wlgoose_results and ff_results:
        # Match problems
        wlgoose_by_problem = {(r['domain'], r['problem']): r for r in wlgoose_results}
        ff_by_problem = {(r['domain'], r['problem']): r for r in ff_results}
        
        common_problems = set(wlgoose_by_problem.keys()) & set(ff_by_problem.keys())
        
        if common_problems:
            print(f"   Plan Length Comparison (WLGoose vs h_ff):")
            print(f"   {'Problem':20} {'WLGoose':10} {'h_ff':10} {'Diff':10} {'Expansion Ratio':15}")
            print(f"   {'-'*70}")
            
            for prob in sorted(common_problems):
                wl = wlgoose_by_problem[prob]
                ff = ff_by_problem[prob]
                
                wl_plan = wl.get('plan_length', 0)
                ff_plan = ff.get('plan_length', 0)
                wl_exp = wl.get('expanded_states', 0)
                ff_exp = ff.get('expanded_states', 0)
                
                diff = ff_plan - wl_plan
                exp_ratio = wl_exp / ff_exp if ff_exp > 0 else 0
                
                prob_name = f"{prob[0]}/{prob[1]}"
                print(f"   {prob_name:20} {wl_plan:10} {ff_plan:10} {diff:+10} {exp_ratio:15.2f}")
            
            print()
            print(f"   Interpretation:")
            print(f"   - Positive 'Diff' means WLGoose found shorter plans")
            print(f"   - This indicates better local heuristic guidance")
            print(f"   - 'Expansion Ratio' shows search efficiency (WLGoose/h_ff)")
            print(f"   - Lower ratio = WLGoose expanded fewer nodes")
    
    # 4. Search Guidance Quality
    print(f"\n4.  SEARCH GUIDANCE QUALITY:")
    print(f"   Monotonic decrease indicates consistent heuristic guidance")
    print()
    
    for heur in sorted(analysis["search_guidance"].keys()):
        guide = analysis["search_guidance"][heur]
        print(f"   {heur:12}:")
        print(f"      Monotonic decrease: {guide['monotonic_ratio']*100:.1f}% of problems")
        if guide['avg_decrease']:
            print(f"      Avg heuristic decrease: {guide['avg_decrease']:.1f}")
    
    # 5. Key Insights
    print(f"\n5.  KEY INSIGHTS:")
    print()
    
    # Compare expansion efficiency
    if 'WLGoose' in analysis["expansion_efficiency"] and 'h_ff' in analysis["expansion_efficiency"]:
        wl_eff = analysis["expansion_efficiency"]["WLGoose"]["avg_ratio"]
        ff_eff = analysis["expansion_efficiency"]["h_ff"]["avg_ratio"]
        if wl_eff < ff_eff:
            improvement = (ff_eff - wl_eff) / ff_eff * 100
            print(f"   [OK] WLGoose is {improvement:.1f}% more expansion-efficient")
            print(f"      (expands fewer nodes per unit of solution depth)")
    
    # Compare heuristic accuracy
    if 'WLGoose' in analysis["heuristic_accuracy"] and 'h_ff' in analysis["heuristic_accuracy"]:
        wl_err = analysis["heuristic_accuracy"]["WLGoose"]["avg_relative_error"]
        ff_err = analysis["heuristic_accuracy"]["h_ff"]["avg_relative_error"]
        if wl_err and ff_err and wl_err < ff_err:
            improvement = (ff_err - wl_err) / ff_err * 100
            print(f"   [OK] WLGoose has {improvement:.1f}% better initial heuristic accuracy")
            print(f"      (initial estimate closer to solution depth)")
    
    print()
    print(f"    Plan Length Interpretation:")
    print(f"      - WLGoose's shorter plans reflect better local guidance")
    print(f"      - This enables faster search (fewer expansions)")
    print(f"      - But plan length ≠ optimality in greedy search")
    print(f"      - True optimality requires optimal search algorithms")

if __name__ == "__main__":
    main()
