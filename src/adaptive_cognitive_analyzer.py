#!/usr/bin/env python3
"""
Adaptive Cognitive Strategy Analyzer
Tests whether bats that adaptively switch cognitive strategies based on terrain complexity
achieve higher overall fitness than pure-strategy bats.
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


class AdaptiveCognitiveBat(AdvancedBat):
    """Bat with adaptive cognitive strategy based on terrain complexity"""

    def __init__(self, x, y, z, strategy_type="adaptive"):
        super().__init__(x, y, z, strategy=HuntingStrategy.AGGRESSIVE)
        self.strategy_type = strategy_type
        self.cognitive_load = 0.0
        self.decisions_made = 0
        self.energy_spent_cognitive = 0.0
        self.energy_spent_physical = 0.0
        self.terrain_transitions = 0
        self.obstacle_avoidance_count = 0
        self.path_planning_complexity = 0.0
        self.terrain_exposure = defaultdict(int)
        
        # Adaptive strategy specific
        self.current_cognitive_mode = "simple"  # "simple" or "complex"
        self.terrain_complexity_history = []
        self.strategy_switches = 0
        self.switching_cooldown = 0
        self.terrain_complexity_threshold = 2.0  # Switch to complex if terrain complexity < this
        self.metacognitive_cost = 0.0  # Energy spent monitoring and deciding to switch

    def calculate_local_terrain_complexity(self, terrain, radius=5):
        """Calculate terrain complexity in local area"""
        current_x, current_y = int(self.x), int(self.y)
        complexity_score = 0.0
        terrain_counts = defaultdict(int)
        
        # Sample terrain in local area
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                x, y = current_x + dx, current_y + dy
                if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
                    terrain_type = terrain[y][x]
                    terrain_counts[terrain_type] += 1
                    
                    # Base complexity by terrain type
                    if terrain_type == TerrainType.OPEN:
                        complexity_score += 1.0
                    elif terrain_type == TerrainType.FOREST:
                        complexity_score += 3.0
                    elif terrain_type == TerrainType.CAVE:
                        complexity_score += 4.0
                    elif terrain_type == TerrainType.WATER:
                        complexity_score += 1.5
        
        # Calculate diversity penalty (more diverse terrain = more complex)
        diversity = len([t for t in terrain_counts.values() if t > 0])
        complexity_score += diversity * 0.5
        
        # Normalize by area sampled
        area_sampled = (2 * radius + 1) ** 2
        normalized_complexity = complexity_score / area_sampled
        
        return normalized_complexity

    def should_switch_cognitive_mode(self, terrain_complexity):
        """Decide whether to switch cognitive mode based on terrain complexity"""
        if self.strategy_type != "adaptive":
            return False
            
        if self.switching_cooldown > 0:
            self.switching_cooldown -= 1
            return False
        
        # Switching logic
        if self.current_cognitive_mode == "simple":
            # Switch to complex if terrain is simple enough
            if terrain_complexity < self.terrain_complexity_threshold:
                return True
        else:  # current_cognitive_mode == "complex"
            # Switch to simple if terrain becomes complex
            if terrain_complexity > self.terrain_complexity_threshold * 1.5:
                return True
        
        return False

    def switch_cognitive_mode(self, new_mode):
        """Switch cognitive mode and incur metacognitive cost"""
        if self.current_cognitive_mode != new_mode:
            self.current_cognitive_mode = new_mode
            self.strategy_switches += 1
            self.switching_cooldown = 10  # Prevent rapid switching
            
            # Metacognitive cost for strategy switching
            switch_cost = ENERGY_PER_ECHOLOCATION * 2.0  # Switching is expensive
            self.metacognitive_cost += switch_cost
            self.energy_spent_cognitive += switch_cost

    def enhanced_ping(self, ents, terrain):
        """Ping with adaptive cognitive strategy"""
        # Get current terrain
        current_x, current_y = int(self.x), int(self.y)
        if 0 <= current_x < GRID_SIZE and 0 <= current_y < GRID_SIZE:
            current_terrain = terrain[current_y][current_x]
            self.terrain_exposure[current_terrain] += 1
        else:
            current_terrain = TerrainType.OPEN

        # Calculate local terrain complexity for adaptive bats
        if self.strategy_type == "adaptive":
            local_complexity = self.calculate_local_terrain_complexity(terrain)
            self.terrain_complexity_history.append(local_complexity)
            
            # Check if we should switch cognitive mode
            if self.should_switch_cognitive_mode(local_complexity):
                new_mode = "complex" if self.current_cognitive_mode == "simple" else "simple"
                self.switch_cognitive_mode(new_mode)
        else:
            local_complexity = 2.0  # Default for non-adaptive bats

        # Base echolocation cost
        base_cost = ENERGY_PER_ECHOLOCATION

        # Terrain interference affects cognitive processing
        terrain_interference = 0.0
        if current_terrain == TerrainType.FOREST:
            terrain_interference = 0.9
        elif current_terrain == TerrainType.CAVE:
            terrain_interference = 0.3
        elif current_terrain == TerrainType.WATER:
            terrain_interference = 0.1

        # Cognitive cost calculation
        cognitive_cost = base_cost * (1.0 + terrain_interference)
        
        # Add strategy-based cognitive cost
        if self.strategy_type == "adaptive":
            # Adaptive bats pay extra for monitoring
            cognitive_cost *= 1.2
            # Plus mode-specific cost
            if self.current_cognitive_mode == "complex":
                cognitive_cost *= 1.5
        elif self.strategy_type == "complex":
            cognitive_cost *= 1.5
        # Simple strategy: no additional multiplier

        # Track cognitive energy expenditure
        self.energy_spent_cognitive += cognitive_cost

        # Call parent ping
        echoes = super().ping(ents, terrain)

        # Add cognitive and terrain information to echoes
        for echo in echoes:
            echo['cognitive_cost'] = cognitive_cost
            echo['terrain_interference'] = terrain_interference
            echo['local_complexity'] = local_complexity

            # Calculate path planning complexity
            target_pos = echo['pos']
            target_x, target_y = int(target_pos[0]), int(target_pos[1])
            if 0 <= target_x < GRID_SIZE and 0 <= target_y < GRID_SIZE:
                target_terrain = terrain[target_y][target_x]
                path_length = echo['dist']
                
                # Path complexity calculation
                path_complexity = 1.0
                if current_terrain == TerrainType.FOREST:
                    path_complexity += path_length * 0.5
                    self.obstacle_avoidance_count += 1
                elif current_terrain == TerrainType.CAVE:
                    path_complexity += path_length * 0.8
                    self.obstacle_avoidance_count += 2
                elif current_terrain == TerrainType.WATER:
                    path_complexity += path_length * 0.2

                # Compounding effect
                if current_terrain in [TerrainType.FOREST, TerrainType.CAVE] and path_length > 5:
                    path_complexity *= 1.5

                echo['path_complexity'] = path_complexity
            else:
                echo['path_complexity'] = 1.0

        return echoes

    def make_decision(self, echoes, complexity_level=None):
        """Make decision with specified or current complexity level"""
        self.decisions_made += 1
        
        # Use current cognitive mode if not specified
        if complexity_level is None:
            complexity_level = self.current_cognitive_mode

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

                    # Distance factor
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

                    # Terrain complexity factor
                    path_complexity = echo.get('path_complexity', 1.0)
                    if path_complexity < 2.0:
                        score += 2
                    elif path_complexity > 5.0:
                        score -= 1

                    # Local terrain factor (prefer simpler areas for complex cognition)
                    local_complexity = echo.get('local_complexity', 2.0)
                    if local_complexity < 1.5:
                        score += 1
                    elif local_complexity > 3.0:
                        score -= 1

                    # Random factor
                    score += random.uniform(0, 1)

                    if score > best_score:
                        best_score = score
                        best_echo = echo

                return best_echo
            return None
        else:
            return None

    def hunt_with_adaptive_cognition(self, echoes):
        """Hunt with adaptive cognitive load tracking"""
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

    def get_adaptive_cognitive_metrics(self):
        """Calculate adaptive cognitive efficiency metrics"""
        total_energy_spent = self.energy_spent_cognitive + self.energy_spent_physical
        if total_energy_spent > 0:
            cognitive_ratio = self.energy_spent_cognitive / total_energy_spent
            physical_ratio = self.energy_spent_physical / total_energy_spent
        else:
            cognitive_ratio = 0
            physical_ratio = 0

        # Calculate terrain complexity exposure
        total_exposure = sum(self.terrain_exposure.values())
        terrain_diversity = len([t for t in self.terrain_exposure.values() if t > 0])

        # Adaptive-specific metrics
        avg_complexity = statistics.mean(self.terrain_complexity_history) if self.terrain_complexity_history else 2.0
        complexity_std = statistics.stdev(self.terrain_complexity_history) if len(self.terrain_complexity_history) > 1 else 0

        return {
                'total_energy_spent': total_energy_spent,
                'cognitive_ratio': cognitive_ratio,
                'physical_ratio': physical_ratio,
                'decisions_per_tick': self.decisions_made / max(1, len(self.path)),
                'energy_per_decision': self.energy_spent_cognitive / max(1, self.decisions_made),
                'terrain_transitions': self.terrain_transitions,
                'obstacle_avoidance_count': self.obstacle_avoidance_count,
                'path_planning_complexity': self.path_planning_complexity / max(1, self.decisions_made),
                'terrain_diversity': terrain_diversity,
                'terrain_exposure': dict(self.terrain_exposure),
                'strategy_type': self.strategy_type,
                'current_cognitive_mode': self.current_cognitive_mode,
                'strategy_switches': self.strategy_switches,
                'metacognitive_cost': self.metacognitive_cost,
                'avg_terrain_complexity': avg_complexity,
                'terrain_complexity_std': complexity_std,
                'cognitive_flexibility_score': self.strategy_switches / max(1, self.decisions_made) * 100
                }


def generate_mixed_terrain():
    """Generate mixed terrain with varying complexity zones"""
    terrain = [[TerrainType.OPEN for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

    # Create zones of different complexity
    zones = [
        # Open zone (top-left)
        {'center': (15, 15), 'radius': 8, 'type': TerrainType.OPEN},
        # Forest zone (top-right)  
        {'center': (35, 15), 'radius': 10, 'type': TerrainType.FOREST},
        # Cave zone (bottom-left)
        {'center': (15, 35), 'radius': 6, 'type': TerrainType.CAVE},
        # Mixed zone (bottom-right)
        {'center': (35, 35), 'radius': 8, 'type': TerrainType.FOREST},
        # Water features
        {'center': (25, 25), 'radius': 4, 'type': TerrainType.WATER},
    ]

    # Apply zones
    for zone in zones:
        cx, cy = zone['center']
        radius = zone['radius']
        terrain_type = zone['type']
        
        for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
            for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                if math.hypot(x-cx, y-cy) <= radius:
                    terrain[y][x] = terrain_type

    # Add some random small features for complexity
    for _ in range(10):
        fx, fy = random.randint(5, 45), random.randint(5, 45)
        feature_type = random.choice([TerrainType.FOREST, TerrainType.OPEN])
        for x in range(max(0, fx-2), min(GRID_SIZE, fx+2)):
            for y in range(max(0, fy-2), min(GRID_SIZE, fy+2)):
                if random.random() < 0.3:
                    terrain[y][x] = feature_type

    return terrain


def run_adaptive_cognitive_test(num_runs, strategy_type="adaptive"):
    """Run adaptive cognitive strategy test"""
    print(f"🧠 ADAPTIVE COGNITIVE TEST")
    print(f"Strategy Type: {strategy_type}")
    print(f"Running {num_runs} simulations...\n")

    results = []

    for run in range(num_runs):
        if (run + 1) % 5 == 0:
            print(f"Progress: {run + 1}/{num_runs}")

        # Generate mixed terrain
        terrain = generate_mixed_terrain()
        env = Environment()
        env.time_progression = False
        env.weather = WeatherCondition.CLEAR
        env.time_of_day = TimeOfDay.NIGHT

        # Create bat with specified strategy type
        bat = AdaptiveCognitiveBat(x=25, y=25, z=10, strategy_type=strategy_type)
        
        # Set initial cognitive mode for non-adaptive strategies
        if strategy_type == "simple":
            bat.current_cognitive_mode = "simple"
        elif strategy_type == "complex":
            bat.current_cognitive_mode = "complex"

        bugs = tbugs_3d(10, terrain)  # More bugs for longer simulation

        # Run simulation
        caught = 0
        total_energy_gained = 0

        for t in range(150):  # Longer simulation to see switching behavior
            if bat.is_exhausted():
                break

            # Bug movement
            for bug in bugs:
                if bug.alive:
                    bug.move(bat.pos())

            # Echolocation with adaptive cognitive cost
            if not bat.consume_energy(0.1):
                break

            alive_bugs = [b for b in bugs if b.alive]
            echoes = bat.enhanced_ping(alive_bugs, terrain)

            # Hunt with adaptive cognitive load
            bat.hunt_with_adaptive_cognition(echoes)

            # Check catches
            for bug in bugs:
                if bug.alive and bug.check_caught(bat):
                    caught += 1
                    bat.gain_energy(bug.energy_value)
                    total_energy_gained += bug.energy_value

            if not alive_bugs:
                break

        # Get adaptive cognitive metrics
        cognitive_metrics = bat.get_adaptive_cognitive_metrics()

        results.append({
            'catches': caught,
            'cognitive_metrics': cognitive_metrics,
            'strategy_type': strategy_type,
            'path_length': len(bat.path),
            'energy_gained': total_energy_gained
            })

    return results


def analyze_adaptive_cognitive_results(simple_results, complex_results, adaptive_results):
    """Analyze and compare adaptive cognitive strategy results"""
    print(f"\n🧠 ADAPTIVE COGNITIVE STRATEGY ANALYSIS")
    print("="*80)

    def extract_metrics(results, strategy_name):
        catches = [r['catches'] for r in results]
        cognitive = [r['cognitive_metrics'] for r in results]

        return {
            'strategy': strategy_name,
            'mean_catches': statistics.mean(catches),
            'mean_cognitive_ratio': statistics.mean([c['cognitive_ratio'] for c in cognitive]),
            'mean_energy_per_decision': statistics.mean([c['energy_per_decision'] for c in cognitive]),
            'mean_strategy_switches': statistics.mean([c['strategy_switches'] for c in cognitive]),
            'mean_metacognitive_cost': statistics.mean([c['metacognitive_cost'] for c in cognitive]),
            'mean_cognitive_flexibility': statistics.mean([c['cognitive_flexibility_score'] for c in cognitive]),
            'mean_terrain_diversity': statistics.mean([c['terrain_diversity'] for c in cognitive]),
            'mean_path_length': statistics.mean([r['path_length'] for r in results]),
            'mean_energy_gained': statistics.mean([r['energy_gained'] for r in results])
        }

    simple_metrics = extract_metrics(simple_results, "Simple")
    complex_metrics = extract_metrics(complex_results, "Complex")
    adaptive_metrics = extract_metrics(adaptive_results, "Adaptive")

    # Print comparison table
    print(f"{'Metric':<25} {'Simple':<12} {'Complex':<12} {'Adaptive':<12}")
    print("-" * 85)

    metrics_to_compare = [
        ('Mean Catches', 'mean_catches'),
        ('Cognitive Ratio', 'mean_cognitive_ratio'),
        ('Energy/Decision', 'mean_energy_per_decision'),
        ('Strategy Switches', 'mean_strategy_switches'),
        ('Metacognitive Cost', 'mean_metacognitive_cost'),
        ('Cognitive Flexibility', 'mean_cognitive_flexibility'),
        ('Terrain Diversity', 'mean_terrain_diversity'),
        ('Path Length', 'mean_path_length'),
        ('Energy Gained', 'mean_energy_gained')
    ]

    for display_name, key in metrics_to_compare:
        simple_val = simple_metrics[key]
        complex_val = complex_metrics[key]
        adaptive_val = adaptive_metrics[key]
        
        if 'Ratio' in display_name or 'Flexibility' in display_name:
            print(f"{display_name:<25} {simple_val:<12.3f} {complex_val:<12.3f} {adaptive_val:<12.3f}")
        elif 'Energy' in display_name:
            print(f"{display_name:<25} {simple_val:<12.4f} {complex_val:<12.4f} {adaptive_val:<12.4f}")
        else:
            print(f"{display_name:<25} {simple_val:<12.1f} {complex_val:<12.1f} {adaptive_val:<12.1f}")

    # Key insights
    print(f"\n🧠 ADAPTIVE COGNITION INSIGHTS:")

    # Compare catch success
    simple_catches = simple_metrics['mean_catches']
    complex_catches = complex_metrics['mean_catches']
    adaptive_catches = adaptive_metrics['mean_catches']

    if adaptive_catches > max(simple_catches, complex_catches):
        print("  ✅ Adaptive strategy OUTPERFORMS both pure strategies!")
        print("  💡 Cognitive flexibility provides real evolutionary advantage")
    elif adaptive_catches > min(simple_catches, complex_catches):
        print("  ⚖️  Adaptive strategy is competitive but not dominant")
        print("  💡 Flexibility provides middle-ground performance")
    else:
        print("  ❌ Adaptive strategy underperforms pure strategies")
        print("  💡 Metacognitive costs may outweigh benefits")

    # Analyze cognitive efficiency
    simple_cog = simple_metrics['mean_cognitive_ratio']
    complex_cog = complex_metrics['mean_cognitive_ratio']
    adaptive_cog = adaptive_metrics['mean_cognitive_ratio']

    if adaptive_cog < simple_cog and adaptive_cog < complex_cog:
        print("  ✅ Adaptive strategy most cognitively efficient")
        print("  💡 Strategic switching reduces overall cognitive load")
    elif adaptive_cog > max(simple_cog, complex_cog):
        print("  ⚠️  Adaptive strategy has highest cognitive cost")
        print("  💡 Metacognitive monitoring adds significant overhead")

    # Analyze switching behavior
    switches = adaptive_metrics['mean_strategy_switches']
    flexibility = adaptive_metrics['mean_cognitive_flexibility']

    if switches > 5:
        print(f"  🔄 High switching behavior: {switches:.1f} switches per simulation")
        print("  💡 Bat frequently adapts to changing terrain conditions")
    elif switches > 2:
        print(f"  🔄 Moderate switching behavior: {switches:.1f} switches per simulation")
        print("  💡 Bat selectively adapts to significant terrain changes")
    else:
        print(f"  🔄 Low switching behavior: {switches:.1f} switches per simulation")
        print("  💡 Bat may be too conservative or terrain is uniform")

    # Calculate overall efficiency
    def calculate_efficiency(metrics, results):
        total_energy = statistics.mean([r['cognitive_metrics']['total_energy_spent'] for r in results])
        return metrics['mean_catches'] / total_energy if total_energy > 0 else 0

    simple_eff = calculate_efficiency(simple_metrics, simple_results)
    complex_eff = calculate_efficiency(complex_metrics, complex_results)
    adaptive_eff = calculate_efficiency(adaptive_metrics, adaptive_results)

    print(f"\n🎯 OVERALL EFFICIENCY ANALYSIS:")
    print(f"Simple Strategy Efficiency: {simple_eff:.4f} catches per energy unit")
    print(f"Complex Strategy Efficiency: {complex_eff:.4f} catches per energy unit")
    print(f"Adaptive Strategy Efficiency: {adaptive_eff:.4f} catches per energy unit")

    best_efficiency = max(simple_eff, complex_eff, adaptive_eff)
    if adaptive_eff == best_efficiency:
        print("  🏆 ADAPTIVE STRATEGY WINS - Most energy efficient!")
        print("  💡 Cognitive flexibility optimizes energy use")
    elif adaptive_eff > min(simple_eff, complex_eff):
        print("  ⚖️  Adaptive strategy is moderately efficient")
        print("  💡 Flexibility provides some efficiency benefits")
    else:
        print("  ❌ Adaptive strategy least energy efficient")
        print("  💡 Switching costs may outweigh terrain-specific benefits")

    print(f"\n💡 EVOLUTIONARY IMPLICATIONS:")
    print("  🦇 Cognitive flexibility could be a key evolutionary advantage")
    print("  🧠 Metacognitive abilities may evolve in variable environments")
    print("  🏞️  Habitat heterogeneity may select for adaptive strategies")
    print("  ⚡ Energy optimization drives cognitive evolution")
    
    if adaptive_eff == best_efficiency:
        print("  🎯 Natural selection may favor adaptive cognition in mixed habitats")
    else:
        print("  🎯 Specialized cognition may be favored in stable environments")


def main():
    """Main function"""
    num_runs = 15
    if len(sys.argv) > 1:
        try:
            num_runs = int(sys.argv[1])
        except ValueError:
            print("Usage: python adaptive_cognitive_analyzer.py [num_runs]")
            return

    print("🧠 ADAPTIVE COGNITIVE STRATEGY ANALYZER")
    print("Testing whether adaptive cognitive switching provides evolutionary advantages\n")

    # Test all three strategies
    print(f"\n{'='*60}")
    print("TESTING SIMPLE STRATEGY")
    print(f"{'='*60}")
    simple_results = run_adaptive_cognitive_test(num_runs, "simple")

    print(f"\n{'='*60}")
    print("TESTING COMPLEX STRATEGY")
    print(f"{'='*60}")
    complex_results = run_adaptive_cognitive_test(num_runs, "complex")

    print(f"\n{'='*60}")
    print("TESTING ADAPTIVE STRATEGY")
    print(f"{'='*60}")
    adaptive_results = run_adaptive_cognitive_test(num_runs, "adaptive")

    # Analyze results
    if simple_results and complex_results and adaptive_results:
        analyze_adaptive_cognitive_results(simple_results, complex_results, adaptive_results)

    print(f"\n{'='*80}")
    print("ADAPTIVE COGNITIVE STRATEGY ANALYSIS COMPLETE")
    print(f"{'='*80}")
    print("This analysis reveals whether cognitive flexibility provides")
    print("evolutionary advantages in variable terrain environments.")


if __name__ == "__main__":
    main()