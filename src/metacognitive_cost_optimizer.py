#!/usr/bin/env python3
"""
Metacognitive Cost Optimizer
Tests different metacognitive cost levels to find where adaptive cognition becomes advantageous.
Also explores learning/memory benefits that accumulate over time.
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
from variability_threshold_analyzer import VariabilityThresholdBat, generate_terrain_by_variability, calculate_terrain_variability_score


class LearningAdaptiveBat(VariabilityThresholdBat):
    """Enhanced adaptive bat with learning and memory capabilities"""

    def __init__(self, x, y, z, strategy_type="adaptive", metacognitive_cost_multiplier=1.0, learning_enabled=True):
        super().__init__(x, y, z, strategy_type)
        self.metacognitive_cost_multiplier = metacognitive_cost_multiplier
        self.learning_enabled = learning_enabled
        
        # Learning and memory systems
        self.terrain_memory = defaultdict(lambda: defaultdict(float))  # terrain -> strategy -> success_rate
        self.prey_memory = defaultdict(list)  # prey_type -> list of successful outcomes
        self.path_memory = []  # Remember successful paths
        self.strategy_success_history = defaultdict(list)  # strategy -> success_history
        
        # Learning parameters
        self.learning_rate = 0.1
        self.memory_decay = 0.95  # Forgetting factor
        self.exploration_bonus = 0.1  # Bonus for trying new things

    def switch_cognitive_mode(self, new_mode):
        """Switch cognitive mode with adjustable metacognitive cost"""
        if self.current_cognitive_mode != new_mode:
            self.current_cognitive_mode = new_mode
            self.strategy_switches += 1
            self.switching_cooldown = 10
            
            # Adjustable metacognitive cost
            base_switch_cost = ENERGY_PER_ECHOLOCATION * 2.0
            switch_cost = base_switch_cost * self.metacognitive_cost_multiplier
            self.metacognitive_cost += switch_cost
            self.energy_spent_cognitive += switch_cost

    def learn_from_experience(self, terrain_type, strategy_mode, success, prey_type=None):
        """Update learning systems based on experience"""
        if not self.learning_enabled:
            return
            
        # Update terrain-strategy success memory
        current_success = self.terrain_memory[terrain_type][strategy_mode]
        new_success = current_success * (1 - self.learning_rate) + success * self.learning_rate
        self.terrain_memory[terrain_type][strategy_mode] = new_success
        
        # Update prey memory
        if prey_type:
            self.prey_memory[prey_type].append(success)
            # Keep only recent memories
            if len(self.prey_memory[prey_type]) > 10:
                self.prey_memory[prey_type] = self.prey_memory[prey_type][-10:]
        
        # Update strategy success history
        self.strategy_success_history[strategy_mode].append(success)
        if len(self.strategy_success_history[strategy_mode]) > 20:
            self.strategy_success_history[strategy_mode] = self.strategy_success_history[strategy_mode][-20]

    def get_learned_strategy_preference(self, terrain_type):
        """Get strategy preference based on learned experience"""
        if not self.learning_enabled:
            return None
            
        simple_success = self.terrain_memory[terrain_type]['simple']
        complex_success = self.terrain_memory[terrain_type]['complex']
        
        # Add exploration bonus for underused strategies
        simple_history_len = len(self.strategy_success_history['simple'])
        complex_history_len = len(self.strategy_success_history['complex'])
        total_history = simple_history_len + complex_history_len
        
        if total_history > 0:
            simple_ratio = simple_history_len / total_history
            complex_ratio = complex_history_len / total_history
            
            # Bonus for exploration
            if simple_ratio > 0.8:  # Used simple a lot
                complex_success += self.exploration_bonus
            elif complex_ratio > 0.8:  # Used complex a lot
                simple_success += self.exploration_bonus
        
        # Return preferred strategy
        if simple_success > complex_success:
            return 'simple'
        elif complex_success > simple_success:
            return 'complex'
        else:
            return None  # No preference

    def enhanced_ping(self, ents, terrain):
        """Enhanced ping with learning capabilities"""
        # Get current terrain
        current_x, current_y = int(self.x), int(self.y)
        if 0 <= current_x < GRID_SIZE and 0 <= current_y < GRID_SIZE:
            current_terrain = terrain[current_y][current_x]
            self.terrain_exposure[current_terrain] += 1
        else:
            current_terrain = TerrainType.OPEN

        # Calculate local terrain complexity
        if self.strategy_type == "adaptive":
            local_complexity = self.calculate_local_terrain_complexity(terrain)
            self.terrain_complexity_history.append(local_complexity)
            
            # Enhanced switching logic with learning
            if self.should_switch_cognitive_mode(local_complexity):
                # Check learned preferences
                learned_preference = self.get_learned_strategy_preference(current_terrain)
                
                if learned_preference:
                    new_mode = learned_preference
                else:
                    new_mode = "complex" if self.current_cognitive_mode == "simple" else "simple"
                    
                self.switch_cognitive_mode(new_mode)
        else:
            local_complexity = 2.0

        # Base echolocation cost
        base_cost = ENERGY_PER_ECHOLOCATION

        # Terrain interference
        terrain_interference = 0.0
        if current_terrain == TerrainType.FOREST:
            terrain_interference = 0.9
        elif current_terrain == TerrainType.CAVE:
            terrain_interference = 0.3
        elif current_terrain == TerrainType.WATER:
            terrain_interference = 0.1

        # Cognitive cost calculation
        cognitive_cost = base_cost * (1.0 + terrain_interference)
        
        # Strategy-based costs
        if self.strategy_type == "adaptive":
            # Adaptive bats pay monitoring cost (adjustable)
            cognitive_cost *= (1.0 + 0.2 * self.metacognitive_cost_multiplier)
            
            # Mode-specific cost
            if self.current_cognitive_mode == "complex":
                cognitive_cost *= 1.5
        elif self.strategy_type == "complex":
            cognitive_cost *= 1.5

        # Learning bonus: reduce cost with experience
        if self.learning_enabled and self.strategy_type == "adaptive":
            experience_factor = min(len(self.strategy_success_history[self.current_cognitive_mode]) / 10.0, 1.0)
            cognitive_cost *= (1.0 - 0.1 * experience_factor)  # Up to 10% reduction

        self.energy_spent_cognitive += cognitive_cost

        # Call parent ping
        echoes = super().ping(ents, terrain)

        # Add learning information to echoes
        for echo in echoes:
            echo['cognitive_cost'] = cognitive_cost
            echo['terrain_interference'] = terrain_interference
            echo['local_complexity'] = local_complexity
            echo['current_terrain'] = current_terrain

            # Calculate path complexity
            target_pos = echo['pos']
            target_x, target_y = int(target_pos[0]), int(target_pos[1])
            if 0 <= target_x < GRID_SIZE and 0 <= target_y < GRID_SIZE:
                target_terrain = terrain[target_y][target_x]
                path_length = echo['dist']
                
                path_complexity = 1.0
                if current_terrain == TerrainType.FOREST:
                    path_complexity += path_length * 0.5
                    self.obstacle_avoidance_count += 1
                elif current_terrain == TerrainType.CAVE:
                    path_complexity += path_length * 0.8
                    self.obstacle_avoidance_count += 2
                elif current_terrain == TerrainType.WATER:
                    path_complexity += path_length * 0.2

                if current_terrain in [TerrainType.FOREST, TerrainType.CAVE] and path_length > 5:
                    path_complexity *= 1.5

                echo['path_complexity'] = path_complexity
            else:
                echo['path_complexity'] = 1.0

        return echoes

    def hunt_with_adaptive_cognition(self, echoes):
        """Hunt with learning and adaptive cognitive load tracking"""
        # Make decision using current cognitive mode
        target = self.make_decision(echoes)

        if target:
            dx, dy, dz = target["direction"]
            dist = target["dist"]

            if dist > 0:
                dx, dy, dz = dx/dist, dy/dist, dz/dist
            else:
                dx, dy, dz = 0, 0, 0

            self.face = (dx, dy, dz)
            self.energy_spent_physical += ENERGY_PER_MOVE
            super().move(dx * BAT_SPEED, dy * BAT_SPEED, dz * BAT_SPEED)
            self.path.append((self.x, self.y, self.z))

            # Track path planning complexity
            self.path_planning_complexity += target.get('path_complexity', 1.0)

    def end_simulation_step(self, success, prey_type=None, terrain_type=None):
        """Called at end of each simulation step for learning"""
        if self.learning_enabled and terrain_type:
            self.learn_from_experience(terrain_type, self.current_cognitive_mode, success, prey_type)

    def get_learning_metrics(self):
        """Get learning-specific metrics"""
        base_metrics = self.get_variability_metrics()
        
        # Add learning metrics
        learning_metrics = {
            'terrain_memory_size': len(self.terrain_memory),
            'prey_memory_size': len(self.prey_memory),
            'strategy_balance': len(set(self.strategy_success_history.keys())),
            'total_learning_events': sum(len(history) for history in self.strategy_success_history.values())
        }
        
        # Calculate learning effectiveness
        if self.learning_enabled and self.strategy_type == "adaptive":
            simple_success_rate = statistics.mean(self.strategy_success_history['simple']) if self.strategy_success_history['simple'] else 0
            complex_success_rate = statistics.mean(self.strategy_success_history['complex']) if self.strategy_success_history['complex'] else 0
            learning_metrics['simple_success_rate'] = simple_success_rate
            learning_metrics['complex_success_rate'] = complex_success_rate
            learning_metrics['learning_effectiveness'] = (simple_success_rate + complex_success_rate) / 2
        else:
            learning_metrics['learning_effectiveness'] = 0
        
        base_metrics.update(learning_metrics)
        return base_metrics


def run_metacognitive_cost_test(num_runs, variability_level, metacognitive_cost_multiplier, learning_enabled=True):
    """Run test with specific metacognitive cost level"""
    results = []

    for run in range(num_runs):
        # Generate terrain
        terrain = generate_terrain_by_variability(variability_level)
        actual_variability = calculate_terrain_variability_score(terrain)
        
        env = Environment()
        env.time_progression = False
        env.weather = WeatherCondition.CLEAR
        env.time_of_day = TimeOfDay.NIGHT

        # Create bat with specified metacognitive cost
        bat = LearningAdaptiveBat(
            x=25, y=25, z=10, 
            strategy_type="adaptive",
            metacognitive_cost_multiplier=metacognitive_cost_multiplier,
            learning_enabled=learning_enabled
        )

        bugs = tbugs_3d(8, terrain)

        # Run simulation
        for t in range(120):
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

            # Check catches and learning
            for bug in bugs:
                if bug.alive and bug.check_caught(bat):
                    bat.gain_energy(bug.energy_value)
                    # Learning from success
                    current_x, current_y = int(bat.x), int(bat.y)
                    if 0 <= current_x < GRID_SIZE and 0 <= current_y < GRID_SIZE:
                        current_terrain = terrain[current_y][current_x]
                        bat.end_simulation_step(True, bug.bug_type.value, current_terrain)

            if not alive_bugs:
                break

        # Get metrics
        metrics = bat.get_learning_metrics()
        metrics['actual_variability'] = actual_variability
        metrics['target_variability_level'] = variability_level
        metrics['metacognitive_cost_multiplier'] = metacognitive_cost_multiplier
        metrics['learning_enabled'] = learning_enabled
        metrics['run'] = run
        
        results.append(metrics)

    return results


def analyze_metacognitive_costs(all_results):
    """Analyze results across different metacognitive cost levels"""
    print(f"\n🧠 METACOGNITIVE COST OPTIMIZATION ANALYSIS")
    print("="*80)
    
    # Group results by metacognitive cost level
    grouped_results = defaultdict(list)
    
    for result in all_results:
        cost_mult = result['metacognitive_cost_multiplier']
        grouped_results[cost_mult].append(result)
    
    # Calculate averages for each cost level
    summary_data = []
    
    for cost_mult in sorted(grouped_results.keys()):
        results = grouped_results[cost_mult]
        
        avg_fitness = statistics.mean([r['fitness_score'] for r in results])
        avg_net_energy = statistics.mean([r['net_energy_balance'] for r in results])
        avg_catches = statistics.mean([r['catches'] for r in results])
        avg_efficiency = statistics.mean([r['energy_efficiency'] for r in results])
        avg_switches = statistics.mean([r['strategy_switches'] for r in results])
        avg_learning = statistics.mean([r['learning_effectiveness'] for r in results])
        
        summary_data.append({
            'cost_multiplier': cost_mult,
            'fitness_score': avg_fitness,
            'net_energy_balance': avg_net_energy,
            'catches': avg_catches,
            'energy_efficiency': avg_efficiency,
            'strategy_switches': avg_switches,
            'learning_effectiveness': avg_learning
        })
    
    # Print comparison table
    print(f"{'Cost Mult':<10} {'Fitness':<10} {'Net Energy':<12} {'Catches':<8} {'Efficiency':<12} {'Switches':<10} {'Learning':<10}")
    print("-" * 90)
    
    for data in summary_data:
        print(f"{data['cost_multiplier']:<10.2f} {data['fitness_score']:<10.3f} {data['net_energy_balance']:<12.3f} "
              f"{data['catches']:<8.1f} {data['energy_efficiency']:<12.3f} {data['strategy_switches']:<10.1f} "
              f"{data['learning_effectiveness']:<10.3f}")
    
    # Find optimal cost level
    best_fitness_data = max(summary_data, key=lambda x: x['fitness_score'])
    optimal_cost_mult = best_fitness_data['cost_multiplier']
    
    print(f"\n🎯 OPTIMAL METACOGNITIVE COST LEVEL:")
    print(f"  Best cost multiplier: {optimal_cost_mult:.2f}")
    print(f"  Best fitness score: {best_fitness_data['fitness_score']:.3f}")
    print(f"  Net energy balance: {best_fitness_data['net_energy_balance']:+.3f}")
    
    # Analysis of cost effects
    print(f"\n📊 COST EFFECT ANALYSIS:")
    
    low_cost = [d for d in summary_data if d['cost_multiplier'] <= 0.5]
    medium_cost = [d for d in summary_data if 0.5 < d['cost_multiplier'] <= 1.0]
    high_cost = [d for d in summary_data if d['cost_multiplier'] > 1.0]
    
    if low_cost:
        avg_low_fitness = statistics.mean([d['fitness_score'] for d in low_cost])
        print(f"  Low cost (≤0.5): Average fitness {avg_low_fitness:.3f}")
    
    if medium_cost:
        avg_med_fitness = statistics.mean([d['fitness_score'] for d in medium_cost])
        print(f"  Medium cost (0.5-1.0): Average fitness {avg_med_fitness:.3f}")
    
    if high_cost:
        avg_high_fitness = statistics.mean([d['fitness_score'] for d in high_cost])
        print(f"  High cost (>1.0): Average fitness {avg_high_fitness:.3f}")
    
    # Learning effectiveness analysis
    learning_enabled_results = [r for r in all_results if r['learning_enabled']]
    if learning_enabled_results:
        avg_learning = statistics.mean([r['learning_effectiveness'] for r in learning_enabled_results])
        print(f"\n🧠 LEARNING EFFECTIVENESS:")
        print(f"  Average learning effectiveness: {avg_learning:.3f}")
        
        # Correlate learning with fitness
        fitness_values = [r['fitness_score'] for r in learning_enabled_results]
        learning_values = [r['learning_effectiveness'] for r in learning_enabled_results]
        
        if len(fitness_values) > 1:
            correlation = statistics.correlation(fitness_values, learning_values) if len(set(fitness_values)) > 1 else 0
            print(f"  Learning-fitness correlation: {correlation:.3f}")
    
    print(f"\n💡 IMPLICATIONS FOR COGNITIVE EVOLUTION:")
    if optimal_cost_mult < 0.5:
        print(f"  🦇 Low metacognitive costs favor adaptive cognition")
        print(f"  🧠 Efficient switching mechanisms provide evolutionary advantage")
    elif optimal_cost_mult < 1.0:
        print(f"  🦇 Moderate metacognitive costs allow adaptive strategies")
        print(f"  🧠 Balanced cost-benefit trade-offs drive cognitive flexibility")
    else:
        print(f"  🦇 High metacognitive costs favor specialized strategies")
        print(f"  🧠 Cognitive flexibility is too expensive for evolutionary benefit")
    
    if avg_learning > 0.3:
        print(f"  📚 Learning significantly enhances adaptive performance")
        print(f"  🧠 Memory systems provide cumulative advantages")
    else:
        print(f"  📚 Learning provides minimal benefits in current model")
        print(f"  🧠 May need different learning mechanisms or longer timescales")
    
    return optimal_cost_mult


def main():
    """Main function"""
    num_runs = 10
    if len(sys.argv) > 1:
        try:
            num_runs = int(sys.argv[1])
        except ValueError:
            print("Usage: python metacognitive_cost_optimizer.py [num_runs]")
            return

    print("🧠 METACOGNITIVE COST OPTIMIZER")
    print("Finding optimal metacognitive cost levels for adaptive cognition\n")

    all_results = []

    # Test different metacognitive cost multipliers
    cost_multipliers = [0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
    variability_level = 3  # Use high variability to challenge adaptive strategies
    
    print(f"Testing metacognitive cost multipliers at variability level {variability_level}")
    
    for cost_mult in cost_multipliers:
        print(f"\n{'='*50}")
        print(f"TESTING COST MULTIPLIER {cost_mult}")
        print(f"{'='*50}")
        
        results = run_metacognitive_cost_test(num_runs, variability_level, cost_mult, learning_enabled=True)
        all_results.extend(results)
        
        # Quick summary
        avg_fitness = statistics.mean([r['fitness_score'] for r in results])
        avg_switches = statistics.mean([r['strategy_switches'] for r in results])
        avg_learning = statistics.mean([r['learning_effectiveness'] for r in results])
        print(f"Average Fitness: {avg_fitness:.3f}, Switches: {avg_switches:.1f}, Learning: {avg_learning:.3f}")

    # Analyze all results
    optimal_cost = analyze_metacognitive_costs(all_results)

    print(f"\n{'='*80}")
    print("METACOGNITIVE COST OPTIMIZATION COMPLETE")
    print(f"{'='*80}")
    print("This analysis reveals the optimal metacognitive cost level")
    print("where adaptive cognitive flexibility becomes evolutionarily advantageous.")


if __name__ == "__main__":
    main()