#!/usr/bin/env python3
"""
Environmental Variability Threshold Analyzer
Tests at what level of environmental variability adaptive cognition becomes evolutionarily advantageous.
Focuses on net energy balance (catches - energy_cost) as the fitness metric.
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
from adaptive_cognitive_analyzer import AdaptiveCognitiveBat


class VariabilityThresholdBat(AdaptiveCognitiveBat):
    """Bat optimized for variability threshold testing with energy balance tracking"""

    def __init__(self, x, y, z, strategy_type="adaptive"):
        super().__init__(x, y, z, strategy_type)
        self.energy_gained_from_food = 0.0
        self.net_energy_balance = 0.0
        self.fitness_score = 0.0
        self.energy_efficiency_history = []

    def gain_energy(self, amount):
        """Override to track energy gained from food"""
        super().gain_energy(amount)
        self.energy_gained_from_food += amount

    def calculate_fitness(self):
        """Calculate evolutionary fitness based on net energy balance"""
        # Net energy balance = energy gained from food - energy spent
        net_balance = self.energy_gained_from_food - (self.energy_spent_cognitive + self.energy_spent_physical)
        
        # Fitness score: positive net balance is good, negative is bad
        # Scale by catches to reward successful hunting
        if self.catches > 0:
            self.fitness_score = net_balance / self.catches
        else:
            self.fitness_score = net_balance  # Penalty for no catches
            
        self.net_energy_balance = net_balance
        return self.fitness_score

    def get_variability_metrics(self):
        """Get comprehensive metrics for variability analysis"""
        fitness = self.calculate_fitness()
        
        return {
            'fitness_score': fitness,
            'net_energy_balance': self.net_energy_balance,
            'energy_gained': self.energy_gained_from_food,
            'energy_spent_total': self.energy_spent_cognitive + self.energy_spent_physical,
            'energy_spent_cognitive': self.energy_spent_cognitive,
            'energy_spent_physical': self.energy_spent_physical,
            'catches': self.catches,
            'energy_per_catch': (self.energy_spent_cognitive + self.energy_spent_physical) / max(1, self.catches),
            'energy_efficiency': self.energy_gained_from_food / max(1, self.energy_spent_cognitive + self.energy_spent_physical),
            'strategy_switches': self.strategy_switches,
            'cognitive_flexibility': self.strategy_switches / max(1, self.decisions_made) * 100,
            'terrain_diversity': len([t for t in self.terrain_exposure.values() if t > 0])
        }


def generate_terrain_by_variability(variability_level):
    """Generate terrain with specified variability level"""
    terrain = [[TerrainType.OPEN for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    
    if variability_level == 0:  # Uniform - all open
        # Add minimal features
        for _ in range(2):
            cx, cy = random.randint(10, 40), random.randint(10, 40)
            radius = 2
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius:
                        terrain[y][x] = TerrainType.FOREST
                        
    elif variability_level == 1:  # Low variability - mostly uniform
        # One large uniform zone
        zone_type = random.choice([TerrainType.FOREST, TerrainType.OPEN])
        cx, cy = random.randint(15, 35), random.randint(15, 35)
        radius = 12
        for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
            for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                if math.hypot(x-cx, y-cy) <= radius:
                    terrain[y][x] = zone_type
                    
    elif variability_level == 2:  # Medium variability - mixed zones
        # 2-3 distinct zones
        num_zones = random.randint(2, 3)
        for i in range(num_zones):
            cx, cy = random.randint(10, 40), random.randint(10, 40)
            radius = random.randint(6, 10)
            zone_type = random.choice([TerrainType.FOREST, TerrainType.OPEN, TerrainType.CAVE])
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius:
                        terrain[y][x] = zone_type
                        
    elif variability_level == 3:  # High variability - many small zones
        # Many small, mixed zones
        num_zones = random.randint(5, 8)
        for i in range(num_zones):
            cx, cy = random.randint(5, 45), random.randint(5, 45)
            radius = random.randint(3, 6)
            zone_type = random.choice([TerrainType.FOREST, TerrainType.OPEN, TerrainType.CAVE, TerrainType.WATER])
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius:
                        terrain[y][x] = zone_type
                        
    elif variability_level == 4:  # Very high variability - patchy, chaotic
        # Many tiny, overlapping zones
        num_zones = random.randint(10, 15)
        for i in range(num_zones):
            cx, cy = random.randint(2, 48), random.randint(2, 48)
            radius = random.randint(2, 4)
            zone_type = random.choice([TerrainType.FOREST, TerrainType.OPEN, TerrainType.CAVE, TerrainType.WATER])
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius and random.random() < 0.7:
                        terrain[y][x] = zone_type

    return terrain


def calculate_terrain_variability_score(terrain):
    """Calculate objective variability score for terrain"""
    terrain_counts = defaultdict(int)
    total_cells = 0
    
    # Count terrain types
    for row in terrain:
        for cell in row:
            terrain_counts[cell] += 1
            total_cells += 1
    
    # Calculate Shannon diversity index
    diversity = 0.0
    for count in terrain_counts.values():
        if count > 0:
            proportion = count / total_cells
            diversity -= proportion * math.log(proportion)
    
    # Calculate patchiness (how fragmented the terrain is)
    patch_changes = 0
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if x < GRID_SIZE - 1 and terrain[y][x] != terrain[y][x+1]:
                patch_changes += 1
            if y < GRID_SIZE - 1 and terrain[y][x] != terrain[y+1][x]:
                patch_changes += 1
    
    max_possible_changes = 2 * GRID_SIZE * (GRID_SIZE - 1)
    patchiness = patch_changes / max_possible_changes
    
    # Combined variability score
    variability_score = diversity + patchiness
    return variability_score


def run_variability_threshold_test(num_runs, variability_level, strategy_type):
    """Run test for specific variability level and strategy"""
    results = []

    for run in range(num_runs):
        # Generate terrain with specified variability
        terrain = generate_terrain_by_variability(variability_level)
        actual_variability = calculate_terrain_variability_score(terrain)
        
        env = Environment()
        env.time_progression = False
        env.weather = WeatherCondition.CLEAR
        env.time_of_day = TimeOfDay.NIGHT

        # Create bat
        bat = VariabilityThresholdBat(x=25, y=25, z=10, strategy_type=strategy_type)
        
        # Set initial cognitive mode for non-adaptive strategies
        if strategy_type == "simple":
            bat.current_cognitive_mode = "simple"
        elif strategy_type == "complex":
            bat.current_cognitive_mode = "complex"

        bugs = tbugs_3d(8, terrain)

        # Run simulation
        for t in range(120):  # Standardized length
            if bat.is_exhausted():
                break

            # Bug movement
            for bug in bugs:
                if bug.alive:
                    bug.move(bat.pos())

            # Echolocation
            if not bat.consume_energy(0.1):
                break

            alive_bugs = [b for b in bugs if b.alive]
            echoes = bat.enhanced_ping(alive_bugs, terrain)

            # Hunt
            bat.hunt_with_adaptive_cognition(echoes)

            # Check catches
            for bug in bugs:
                if bug.alive and bug.check_caught(bat):
                    bat.gain_energy(bug.energy_value)

            if not alive_bugs:
                break

        # Get metrics
        metrics = bat.get_variability_metrics()
        metrics['actual_variability'] = actual_variability
        metrics['target_variability_level'] = variability_level
        metrics['strategy'] = strategy_type
        metrics['run'] = run

        results.append(metrics)

    return results


def analyze_variability_threshold(all_results):
    """Analyze results to find evolutionary tipping point"""
    print(f"\n🎯 ENVIRONMENTAL VARIABILITY THRESHOLD ANALYSIS")
    print("="*80)
    
    # Group results by variability level and strategy
    grouped_results = defaultdict(lambda: defaultdict(list))

    for result in all_results:
        var_level = result['target_variability_level']
        strategy = result['strategy']
        grouped_results[var_level][strategy].append(result)
    
    # Calculate averages for each combination
    summary_data = []
    
    for var_level in sorted(grouped_results.keys()):
        for strategy in ['simple', 'complex', 'adaptive']:
            if strategy in grouped_results[var_level]:
                results = grouped_results[var_level][strategy]
                
                avg_fitness = statistics.mean([r['fitness_score'] for r in results])
                avg_net_energy = statistics.mean([r['net_energy_balance'] for r in results])
                avg_catches = statistics.mean([r['catches'] for r in results])
                avg_efficiency = statistics.mean([r['energy_efficiency'] for r in results])
                avg_variability = statistics.mean([r['actual_variability'] for r in results])
                
                summary_data.append({
                    'variability_level': var_level,
                    'actual_variability': avg_variability,
                    'strategy': strategy,
                    'fitness_score': avg_fitness,
                    'net_energy_balance': avg_net_energy,
                    'catches': avg_catches,
                    'energy_efficiency': avg_efficiency
                })
    
    # Print comparison table
    print(f"{'Var Level':<10} {'Actual Var':<12} {'Strategy':<10} {'Fitness':<10} {'Net Energy':<12} {'Catches':<8} {'Efficiency':<12}")
    print("-" * 90)
    
    for data in sorted(summary_data, key=lambda x: (x['variability_level'], x['strategy'])):
        print(f"{data['variability_level']:<10} {data['actual_variability']:<12.3f} {data['strategy']:<10} "
              f"{data['fitness_score']:<10.3f} {data['net_energy_balance']:<12.3f} {data['catches']:<8.1f} "
              f"{data['energy_efficiency']:<12.3f}")
    
    # Find tipping points
    print(f"\n🔍 EVOLUTIONARY TIPPING POINT ANALYSIS:")
    
    # For each variability level, find the winning strategy
    tipping_points = []
    
    for var_level in sorted(grouped_results.keys()):
        strategies = grouped_results[var_level]
        
        if len(strategies) >= 2:  # Need at least 2 strategies to compare
            best_strategy = None
            best_fitness = -999
            
            for strategy, results in strategies.items():
                avg_fitness = statistics.mean([r['fitness_score'] for r in results])
                if avg_fitness > best_fitness:
                    best_fitness = avg_fitness
                    best_strategy = strategy
            
            avg_variability = statistics.mean([r['actual_variability'] for r in strategies[best_strategy]])
            
            tipping_points.append({
                'variability_level': var_level,
                'actual_variability': avg_variability,
                'winning_strategy': best_strategy,
                'winning_fitness': best_fitness
            })
            
            print(f"  Variability {var_level}: {best_strategy.upper()} wins (fitness: {best_fitness:.3f})")
    
    # Find where adaptive strategy starts winning
    adaptive_wins = [tp for tp in tipping_points if tp['winning_strategy'] == 'adaptive']
    
    if adaptive_wins:
        first_adaptive_win = min(adaptive_wins, key=lambda x: x['variability_level'])
        threshold_variability = first_adaptive_win['actual_variability']
        
        print(f"\n🎯 KEY FINDING:")
        print(f"  Adaptive strategy becomes advantageous at variability level: {first_adaptive_win['variability_level']}")
        print(f"  Actual variability threshold: {threshold_variability:.3f}")
        print(f"  Above this threshold, cognitive flexibility provides evolutionary advantage")
        
        # Analyze the transition
        below_threshold = [tp for tp in tipping_points if tp['variability_level'] < first_adaptive_win['variability_level']]
        above_threshold = [tp for tp in tipping_points if tp['variability_level'] >= first_adaptive_win['variability_level']]
        
        if below_threshold:
            below_strategies = [tp['winning_strategy'] for tp in below_threshold]
            common_below = max(set(below_strategies), key=below_strategies.count)
            print(f"  Below threshold: {common_below} strategy dominates")
        
        if above_threshold:
            above_strategies = [tp['winning_strategy'] for tp in above_threshold]
            common_above = max(set(above_strategies), key=above_strategies.count)
            print(f"  Above threshold: {common_above} strategy dominates")
    else:
        print(f"\n🎯 KEY FINDING:")
        print(f"  Adaptive strategy NEVER wins in tested variability range")
        print(f"  Metacognitive costs may always outweigh benefits")
        print(f"  Specialized strategies may always be evolutionarily preferred")
    
    # Energy balance analysis
    print(f"\n⚖️  ENERGY BALANCE ANALYSIS:")
    
    for var_level in sorted(grouped_results.keys()):
        strategies = grouped_results[var_level]
        
        print(f"\n  Variability Level {var_level}:")
        for strategy, results in strategies.items():
            avg_net_energy = statistics.mean([r['net_energy_balance'] for r in results])
            positive_balance = len([r for r in results if r['net_energy_balance'] > 0])
            positive_percentage = (positive_balance / len(results)) * 100
            
            print(f"    {strategy.capitalize()}: Net Energy {avg_net_energy:+.2f}, "
                  f"Positive Balance {positive_percentage:.1f}%")
    
    print(f"\n💡 ECOLOGICAL IMPLICATIONS:")
    if adaptive_wins:
        print(f"  🦇 Bats in highly variable environments should evolve adaptive cognition")
        print(f"  🧠 Metacognitive abilities are selected for in patchy habitats")
        print(f"  🏞️  Habitat fragmentation drives cognitive flexibility evolution")
        print(f"  ⚡ Environmental variability threshold determines cognitive strategy")
    else:
        print(f"  🦇 Specialized cognition may be evolutionarily preferred")
        print(f"  🧠 Metacognitive costs are too high for adaptive strategies")
        print(f"  🏞️  Habitat stability favors cognitive specialists")
        print(f"  ⚡ Energy conservation trumps cognitive flexibility")
    
    return tipping_points


def main():
    """Main function"""
    num_runs = 12
    if len(sys.argv) > 1:
        try:
            num_runs = int(sys.argv[1])
        except ValueError:
            print("Usage: python variability_threshold_analyzer.py [num_runs]")
            return

    print("🎯 ENVIRONMENTAL VARIABILITY THRESHOLD ANALYZER")
    print("Finding the tipping point where adaptive cognition becomes evolutionarily advantageous\n")

    all_results = []

    # Test across variability levels 0-4
    for variability_level in range(5):
        print(f"\n{'='*60}")
        print(f"TESTING VARIABILITY LEVEL {variability_level}")
        print(f"{'='*60}")
        
        for strategy_type in ['simple', 'complex', 'adaptive']:
            print(f"\n--- {strategy_type.upper()} Strategy ---")
            results = run_variability_threshold_test(num_runs, variability_level, strategy_type)
            all_results.extend(results)
            
            # Quick summary
            avg_fitness = statistics.mean([r['fitness_score'] for r in results])
            avg_net_energy = statistics.mean([r['net_energy_balance'] for r in results])
            print(f"Average Fitness: {avg_fitness:.3f}, Net Energy: {avg_net_energy:+.2f}")

    # Analyze all results
    tipping_points = analyze_variability_threshold(all_results)

    print(f"\n{'='*80}")
    print("ENVIRONMENTAL VARIABILITY THRESHOLD ANALYSIS COMPLETE")
    print(f"{'='*80}")
    print("This analysis reveals the environmental conditions where")
    print("adaptive cognitive flexibility becomes evolutionarily advantageous.")


if __name__ == "__main__":
    main()