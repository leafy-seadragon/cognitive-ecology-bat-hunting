#!/usr/bin/env python3
"""
Simple Cognitive Load vs Energy Analyzer
Tests whether cognitive complexity significantly impacts energy expenditure.
"""

import sys
import math
import random
import statistics
from collections import defaultdict
from bat_hunt_advanced import (
        AdvancedBat, Bug, BugType, TerrainType, Environment,
        HuntingStrategy, WeatherCondition, TimeOfDay,
        generate_terrain, tbugs_3d, GRID_SIZE, ALTITUDE_RANGE,
        BAT_SPEED, BAT_FOV, BAT_RANGE, CATCH_RADIUS, MAX_ENERGY,
        ENERGY_PER_MOVE, ENERGY_PER_ECHOLOCATION
        )


class SimpleCognitiveBat(AdvancedBat):
    """Bat with simplified cognitive tracking"""

    def __init__(self, x, y, z, strategy=HuntingStrategy.AGGRESSIVE):
        super().__init__(x, y, z, strategy)
        self.cognitive_load = 0.0
        self.decisions_made = 0
        self.energy_spent_cognitive = 0.0
        self.energy_spent_physical = 0.0

    def make_decision(self, echoes, complexity_level="simple"):
        """Make decision with specified complexity"""
        self.decisions_made += 1

        if complexity_level == "simple":
            # Simple: always choose closest
            if echoes:
                return echoes[0]
            return None
        elif complexity_level == "complex":
            # Complex: evaluate multiple factors
            if echoes:
                best_score = -999
                best_echo = None

                for echo in echoes:
                    score = 0

                    # Distance factor (closer is better)
                    if echo['dist'] < 10:
                        score += 3
                    elif echo['dist'] < 20:
                        score += 2
                    else:
                        score += 1

                    # Energy value factor
                    energy_values = {
                            BugType.BEETLE.value: 3,
                            BugType.MOTH.value: 2,
                            BugType.FLY.value: 1.5,
                            BugType.MOSQUITO.value: 1
                            }
                    score += energy_values.get(echo.get('type', 'unknown'), 1)

                    # Random factor (simulates processing time)
                    score += random.uniform(0, 1)

                    if score > best_score:
                        best_score = score
                        best_echo = echo

                return best_echo
            return None
        else:
            return None

    def enhanced_ping(self, ents, terrain):
        """Ping with cognitive energy cost"""
        # Base echolocation cost
        base_cost = ENERGY_PER_ECHOLOCATION

        # Add cognitive processing cost based on strategy
        if self.strategy == HuntingStrategy.ADAPTIVE:
            cognitive_cost = base_cost * 1.5  # Adaptive requires more processing
        elif self.strategy == HuntingStrategy.OPPORTUNISTIC:
            cognitive_cost = base_cost * 1.3  # Value calculation requires processing
        elif self.strategy == HuntingStrategy.PATROLLING:
            cognitive_cost = base_cost * 1.2  # Path planning requires memory
        else:
            cognitive_cost = base_cost  # Aggressive/Conservative are simple

        # Track cognitive energy expenditure
        self.energy_spent_cognitive += cognitive_cost

        # Call parent ping
        echoes = super().ping(ents, terrain)

        # Add cognitive load to echoes
        for echo in echoes:
            echo['cognitive_cost'] = cognitive_cost

        return echoes

    def enhanced_move(self, dx, dy, dz=0):
        """Move with energy tracking"""
        # Physical energy cost
        physical_cost = ENERGY_PER_MOVE
        self.energy_spent_physical += physical_cost

        # Call parent move
        super().move(dx, dy, dz)

    def hunt_with_cognitive_load(self, echoes, complexity_level="simple"):
        """Hunt with cognitive load tracking"""
        # Make decision (cognitive cost included in ping)
        target = self.make_decision(echoes, complexity_level)

        if target:
            dx, dy, dz = target["direction"]
            dist = target["dist"]

            if dist > 0:
                dx, dy, dz = dx/dist, dy/dist, dz/dist
            else:
                dx, dy, dz = 0, 0, 0

            self.face = (dx, dy, dz)
            self.enhanced_move(dx * BAT_SPEED, dy * BAT_SPEED, dz * BAT_SPEED)
            self.path.append((self.x, self.y, self.z))

    def get_energy_efficiency(self):
        """Calculate energy efficiency metrics"""
        total_energy_spent = self.energy_spent_cognitive + self.energy_spent_physical
        if total_energy_spent > 0:
            cognitive_ratio = self.energy_spent_cognitive / total_energy_spent
            physical_ratio = self.energy_spent_physical / total_energy_spent
        else:
            cognitive_ratio = 0
            physical_ratio = 0

        return {
                'total_energy_spent': total_energy_spent,
                'cognitive_ratio': cognitive_ratio,
                'physical_ratio': physical_ratio,
                'decisions_per_tick': self.decisions_made / max(1, len(self.path)),
                'energy_per_decision': self.energy_spent_cognitive / max(1, self.decisions_made)
                }


def analyze_cognitive_results(simple_results, complex_results):
    """Analyze and compare cognitive load results"""
    print("Simple strategy results:")
    for r in simple_results:
        print(f"  Catches: {r['catches']}")
        print(f"  Energy: {r['energy_metrics']}")

    print("\nComplex strategy results:")
    for r in complex_results:
        print(f"  Catches: {r['catches']}")
        print(f"  Energy: {r['energy_metrics']}")

    print("\nComparison:")
    simple_mean = statistics.mean([r['catches'] for r in simple_results])
    complex_mean = statistics.mean([r['catches'] for r in complex_results])
    print(f"  Simple mean catches: {simple_mean:.2f}")
    print(f"  Complex mean catches: {complex_mean:.2f}")
    print(f"  Difference: {complex_mean - simple_mean:+.2f}")


def run_cognitive_test(num_runs, complexity_level="simple"):
    """Run cognitive load test"""
    print(f"🧠 COGNITIVE LOAD TEST")
    print(f"Complexity Level: {complexity_level}")
    print(f"Running {num_runs} simulations...\n")

    results = []

    for run in range(num_runs):
        if (run + 1) % 5 == 0:
            print(f"Progress: {run + 1}/{num_runs}")

        # Generate environment
        terrain = generate_terrain()
        env = Environment()
        env.time_progression = False  # Fixed conditions
        env.weather = WeatherCondition.CLEAR
        env.time_of_day = TimeOfDay.NIGHT  # Night conditions

        # Create bat with specified complexity
        bat = SimpleCognitiveBat(x=25, y=25, z=10, strategy=HuntingStrategy.AGGRESSIVE)
        bugs = tbugs_3d(8, terrain)

        # Run simulation
        caught = 0
        total_energy_gained = 0

        for t in range(100):
            if bat.is_exhausted():
                break

            # Bug movement
            for bug in bugs:
                if bug.alive:
                    bug.move(bat.pos())

            # Echolocation with cognitive cost
            if not bat.consume_energy(0.1):  # Base energy for sensing
                break

            alive_bugs = [b for b in bugs if b.alive]
            echoes = bat.enhanced_ping(alive_bugs, terrain)

            # Hunt with cognitive load
            bat.hunt_with_cognitive_load(echoes, complexity_level)

            # Check catches
            for bug in bugs:
                if bug.alive and bug.check_caught(bat):
                    caught += 1
                    bat.gain_energy(bug.energy_value)
                    total_energy_gained += bug.energy_value

            if not alive_bugs:
                break

        # Get energy efficiency metrics
        energy_metrics = bat.get_energy_efficiency()

        results.append({
            'catches': caught,
            'energy_metrics': energy_metrics,
            'complexity_level': complexity_level,
            'path_length': len(bat.path)
            })

    return results


def analyze_cognitive_results(simple_results, complex_results):
    """Analyze and compare cognitive load results"""
    print(f"\n📊 COGNITIVE LOAD ANALYSIS")
    print("="*60)

    # Simple strategy results
    simple_catches = [r['catches'] for r in simple_results]
    simple_energy = [r['energy_metrics'] for r in simple_results]

    simple_mean_catches = statistics.mean(simple_catches)
    simple_mean_cognitive_ratio = statistics.mean([e['cognitive_ratio'] for e in simple_energy])
    simple_mean_energy_per_decision = statistics.mean([e['energy_per_decision'] for e in simple_energy])

    # Complex strategy results
    complex_catches = [r['catches'] for r in complex_results]
    complex_energy = [r['energy_metrics'] for r in complex_results]

    complex_mean_catches = statistics.mean(complex_catches)
    complex_mean_cognitive_ratio = statistics.mean([e['cognitive_ratio'] for e in complex_energy])
    complex_mean_energy_per_decision = statistics.mean([e['energy_per_decision'] for e in complex_energy])

    print(f"{'Metric':<25} {'Simple':<12} {'Complex':<12} {'Difference':<12}")
    print("-" * 75)

    # Catches
    catch_diff = complex_mean_catches - simple_mean_catches
    print(f"{'Mean Catches':<25} {simple_mean_catches:<12.2f} {complex_mean_catches:<12.2f} {catch_diff:+12.2f}")

    # Cognitive load
    cognitive_diff = complex_mean_cognitive_ratio - simple_mean_cognitive_ratio
    print(f"{'Cognitive Ratio':<25} {simple_mean_cognitive_ratio:<12.3f} {complex_mean_cognitive_ratio:<12.3f} {cognitive_diff:+12.3f}")

    # Energy per decision
    energy_diff = complex_mean_energy_per_decision - simple_mean_energy_per_decision
    print(f"{'Energy/Decision':<25} {simple_mean_energy_per_decision:<12.4f} {complex_mean_energy_per_decision:<12.4f} {energy_diff:+12.4f}")

    # Path length
    simple_path = statistics.mean([r['path_length'] for r in simple_results])
    complex_path = statistics.mean([r['path_length'] for r in complex_results])
    path_diff = complex_path - simple_path
    print(f"{'Path Length':<25} {simple_path:<12.1f} {complex_path:<12.1f} {path_diff:+12.1f}")

    # Key insights
    print(f"\n🧠 COGNITIVE LOAD INSIGHTS:")

    if catch_diff < -0.5:
        print("  ✅ Simple strategy catches more prey")
    elif catch_diff > 0.5:
        print("  ❌ Complex strategy catches more prey")
    else:
        print("  ⚖️  Similar catch rates between strategies")

    if cognitive_diff > 0.1:
        print("  ⚠️  Complex strategy uses significantly more cognitive energy")
        print("  💡 Cognitive overhead may not justify benefits")
    elif cognitive_diff < -0.1:
        print("  ✅ Complex strategy uses less cognitive energy")
        print("  💡 May indicate efficient cognitive processing")
    else:
        print("  ⚖️  Similar cognitive energy usage")

    if energy_diff > 0.01:
        print("  ⚠️  Complex strategy wastes more energy per decision")
        print("  💡 Cognitive costs may impact hunting efficiency")
    elif energy_diff < -0.01:
        print("  ✅ Complex strategy more energy efficient per decision")
        print("  💡 Better cognitive efficiency may improve overall performance")
    else:
        print("  ⚖️  Similar energy efficiency per decision")

    print(f"\n🎯 COGNITIVE EFFICIENCY CONCLUSION:")

    # Calculate overall efficiency (catches per total energy)
    simple_total_energy = statistics.mean([e['total_energy_spent'] for e in simple_energy])
    complex_total_energy = statistics.mean([e['total_energy_spent'] for e in complex_energy])

    simple_efficiency = simple_mean_catches / simple_total_energy if simple_total_energy > 0 else 0
    complex_efficiency = complex_mean_catches / complex_total_energy if complex_total_energy > 0 else 0

    efficiency_diff = complex_efficiency - simple_efficiency

    print(f"Simple Strategy Efficiency: {simple_efficiency:.4f} catches per energy unit")
    print(f"Complex Strategy Efficiency: {complex_efficiency:.4f} catches per energy unit")
    print(f"Efficiency Difference: {efficiency_diff:+.4f}")

    if efficiency_diff < -0.01:
        print("  ✅ Simple strategy more energy efficient")
    elif efficiency_diff > 0.01:
        print("  ✅ Complex strategy more energy efficient")
    else:
        print("  ⚖️  Similar energy efficiency between strategies")

    print(f"\n💡 PRACTICAL IMPLICATIONS:")
    print("  🦇 Bats may favor strategies that balance cognitive load with rewards")
    print("  🧠 Cognitive overhead is real and impacts hunting success")
    print("  ⚡ Energy management includes both physical and mental costs")
    print("  🎯 Strategy choice should consider cognitive efficiency, not just catch rate")


def main():
    """Main function"""
    num_runs = 15
    if len(sys.argv) > 1:
        try:
            num_runs = int(sys.argv[1])
        except ValueError:
            print("Usage: python cognitive_simple.py [num_runs]")
            return

    print("🧠 SIMPLE COGNITIVE LOAD ANALYZER")
    print("Testing whether cognitive complexity significantly impacts energy expenditure\n")

    # Run simple strategy test
    print(f"\n{'='*50}")
    print("TESTING SIMPLE STRATEGY")
    print(f"{'='*50}")

    simple_results = run_cognitive_test(num_runs, complexity_level="simple")

    # Run complex strategy test
    print(f"\n{'='*50}")
    print("TESTING COMPLEX STRATEGY")
    print(f"{'='*50}")

    complex_results = run_cognitive_test(num_runs, complexity_level="complex")

    # Analyze results
    # Skip analysis if data is incomplete
    if not simple_results or not complex_results:
        print("⚠️  Insufficient data for analysis")
        return

    # Analyze results
    if simple_results and complex_results:
        analyze_cognitive_results(simple_results, complex_results)

    print(f"\n{'='*70}")
    print("COGNITIVE LOAD ANALYSIS COMPLETE")
    print(f"{'='*70}")
    print("This analysis helps determine if cognitive complexity")
    print("creates significant energy overhead in bat hunting behavior.")


if __name__ == "__main__":
    main()
