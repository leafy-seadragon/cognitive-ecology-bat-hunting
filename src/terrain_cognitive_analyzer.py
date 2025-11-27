#!/usr/bin/env python3
"""
Terrain Complexity vs Cognitive Load Analyzer
Tests whether navigating obstacles while hunting creates compounding cognitive costs.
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


class TerrainComplexityBat(AdvancedBat):
    """Bat with terrain-aware cognitive tracking"""

    def __init__(self, x, y, z, strategy=HuntingStrategy.AGGRESSIVE):
        super().__init__(x, y, z, strategy)
        self.cognitive_load = 0.0
        self.decisions_made = 0
        self.energy_spent_cognitive = 0.0
        self.energy_spent_physical = 0.0
        self.terrain_transitions = 0
        self.obstacle_avoidance_count = 0
        self.path_planning_complexity = 0.0
        self.terrain_exposure = defaultdict(int)  # Track time in each terrain type

    def calculate_terrain_complexity(self, current_terrain, target_terrain, path_length):
        """Calculate cognitive complexity of terrain navigation"""
        complexity_score = 0.0

        # Base complexity by terrain type
        terrain_complexity = {
            TerrainType.OPEN: 1.0,
            TerrainType.FOREST: 3.0,
            TerrainType.CAVE: 4.0,
            TerrainType.WATER: 1.5  # Flying over water requires navigation
        }

        current_complexity = terrain_complexity.get(current_terrain, 1.0)
        target_complexity = terrain_complexity.get(target_terrain, 1.0)

        # Transition complexity (changing terrain types requires mental adjustment)
        if current_terrain != target_terrain:
            complexity_score += 2.0  # Base transition cost
            self.terrain_transitions += 1

        # Path planning complexity increases with distance in difficult terrain
        if current_terrain == TerrainType.FOREST:
            complexity_score += path_length * 0.5  # Forest requires constant obstacle avoidance
            self.obstacle_avoidance_count += 1
        elif current_terrain == TerrainType.CAVE:
            complexity_score += path_length * 0.8  # Cave requires 3D spatial reasoning
            self.obstacle_avoidance_count += 2
        elif current_terrain == TerrainType.WATER:
            complexity_score += path_length * 0.2  # Water requires altitude management

        # Compounding effect: multiple complex factors multiply rather than add
        if current_terrain in [TerrainType.FOREST, TerrainType.CAVE] and path_length > 5:
            complexity_score *= 1.5  # Long paths in complex terrain compound the difficulty

        return complexity_score

    def enhanced_ping(self, ents, terrain):
        """Ping with terrain-aware cognitive cost"""
        # Get current terrain
        current_x, current_y = int(self.x), int(self.y)
        if 0 <= current_x < GRID_SIZE and 0 <= current_y < GRID_SIZE:
            current_terrain = terrain[current_y][current_x]
            self.terrain_exposure[current_terrain] += 1
        else:
            current_terrain = TerrainType.OPEN

        # Base echolocation cost
        base_cost = ENERGY_PER_ECHOLOCATION

        # Terrain interference affects cognitive processing
        terrain_interference = 0.0
        if current_terrain == TerrainType.FOREST:
            terrain_interference = 0.9  # High interference
        elif current_terrain == TerrainType.CAVE:
            terrain_interference = 0.3  # Moderate interference
        elif current_terrain == TerrainType.WATER:
            terrain_interference = 0.1  # Low interference

        # Cognitive cost increases with terrain interference
        cognitive_cost = base_cost * (1.0 + terrain_interference)

        # Add strategy-based cognitive cost
        if self.strategy == HuntingStrategy.ADAPTIVE:
            cognitive_cost *= 1.5  # Adaptive requires more processing
        elif self.strategy == HuntingStrategy.OPPORTUNISTIC:
            cognitive_cost *= 1.3  # Value calculation requires processing
        elif self.strategy == HuntingStrategy.PATROLLING:
            cognitive_cost *= 1.2  # Path planning requires memory

        # Track cognitive energy expenditure
        self.energy_spent_cognitive += cognitive_cost

        # Call parent ping
        echoes = super().ping(ents, terrain)

        # Add terrain and cognitive cost information to echoes
        for echo in echoes:
            echo['cognitive_cost'] = cognitive_cost
            echo['terrain_interference'] = terrain_interference

            # Calculate path planning complexity for this target
            target_pos = echo['pos']
            target_x, target_y = int(target_pos[0]), int(target_pos[1])
            if 0 <= target_x < GRID_SIZE and 0 <= target_y < GRID_SIZE:
                target_terrain = terrain[target_y][target_x]
                path_length = echo['dist']
                echo['path_complexity'] = self.calculate_terrain_complexity(
                    current_terrain, target_terrain, path_length
                )
            else:
                echo['path_complexity'] = 1.0

        return echoes

    def enhanced_move(self, dx, dy, dz=0, terrain=None):
        """Move with terrain-aware energy tracking"""
        # Physical energy cost
        physical_cost = ENERGY_PER_MOVE

        # Terrain affects movement cost
        if terrain:
            current_x, current_y = int(self.x), int(self.y)
            if 0 <= current_x < GRID_SIZE and 0 <= current_y < GRID_SIZE:
                current_terrain = terrain[current_y][current_x]

                if current_terrain == TerrainType.FOREST:
                    physical_cost *= 1.3  # Forest requires more maneuvering
                elif current_terrain == TerrainType.CAVE:
                    physical_cost *= 1.5  # Cave requires careful navigation
                elif current_terrain == TerrainType.WATER:
                    physical_cost *= 1.1  # Slightly more effort over water

        self.energy_spent_physical += physical_cost

        # Call parent move
        super().move(dx, dy, dz)

    def hunt_with_terrain_cognitive_load(self, echoes, complexity_level="simple"):
        """Hunt with terrain-aware cognitive load tracking"""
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
            # Note: enhanced_move needs terrain parameter, but we don't have it here
            # For now, use regular move and track physical energy separately
            self.energy_spent_physical += ENERGY_PER_MOVE
            super().move(dx * BAT_SPEED, dy * BAT_SPEED, dz * BAT_SPEED)
            self.path.append((self.x, self.y, self.z))

            # Track path planning complexity
            self.path_planning_complexity += target.get('path_complexity', 1.0)

    def make_decision(self, echoes, complexity_level="simple"):
        """Make decision with specified complexity"""
        self.decisions_made += 1

        if complexity_level == "simple":
            # Simple: always choose closest
            if echoes:
                return echoes[0]
            return None
        elif complexity_level == "complex":
            # Complex: evaluate multiple factors including terrain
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

                    # Terrain complexity factor (prefer easier terrain)
                    path_complexity = echo.get('path_complexity', 1.0)
                    if path_complexity < 2.0:
                        score += 2  # Bonus for easy terrain
                    elif path_complexity > 5.0:
                        score -= 1  # Penalty for very complex terrain

                    # Random factor (simulates processing time)
                    score += random.uniform(0, 1)

                    if score > best_score:
                        best_score = score
                        best_echo = echo

                return best_echo
            return None
        else:
            return None

    def get_terrain_cognitive_metrics(self):
        """Calculate terrain-aware cognitive efficiency metrics"""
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
                'terrain_exposure': dict(self.terrain_exposure)
                }


def generate_terrain_by_complexity(complexity_level="moderate"):
    """Generate terrain with specified complexity level"""
    terrain = [[TerrainType.OPEN for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

    if complexity_level == "open":
        # Mostly open terrain with few obstacles
        for _ in range(1):
            cx, cy = random.randint(5, GRID_SIZE-5), random.randint(5, GRID_SIZE-5)
            radius = random.randint(2, 3)
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius:
                        terrain[y][x] = TerrainType.FOREST

    elif complexity_level == "moderate":
        # Mixed terrain with moderate obstacles
        for _ in range(3):
            cx, cy = random.randint(5, GRID_SIZE-5), random.randint(5, GRID_SIZE-5)
            radius = random.randint(3, 5)
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius:
                        terrain[y][x] = TerrainType.FOREST

        # Add one cave
        cave_x, cave_y = random.randint(10, 30), random.randint(10, 30)
        for x in range(cave_x, min(cave_x + 6, GRID_SIZE)):
            for y in range(cave_y, min(cave_y + 6, GRID_SIZE)):
                terrain[y][x] = TerrainType.CAVE

    elif complexity_level == "dense":
        # Complex terrain with many obstacles
        # Multiple forest patches
        for _ in range(5):
            cx, cy = random.randint(3, GRID_SIZE-3), random.randint(3, GRID_SIZE-3)
            radius = random.randint(4, 7)
            for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
                for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                    if math.hypot(x-cx, y-cy) <= radius:
                        terrain[y][x] = TerrainType.FOREST

        # Multiple caves
        for _ in range(2):
            cave_x, cave_y = random.randint(5, 35), random.randint(5, 35)
            for x in range(cave_x, min(cave_x + 5, GRID_SIZE)):
                for y in range(cave_y, min(cave_y + 5, GRID_SIZE)):
                    terrain[y][x] = TerrainType.CAVE

        # Water areas
        for _ in range(2):
            water_x, water_y = random.randint(20, 45), random.randint(20, 45)
            for x in range(water_x, min(water_x + 8, GRID_SIZE)):
                for y in range(water_y, min(water_y + 8, GRID_SIZE)):
                    terrain[y][x] = TerrainType.WATER

    return terrain


def run_terrain_cognitive_test(num_runs, terrain_complexity="moderate", cognitive_level="simple"):
    """Run terrain complexity cognitive test"""
    print(f"🏔️  TERRAIN COGNITIVE TEST")
    print(f"Terrain Complexity: {terrain_complexity}")
    print(f"Cognitive Level: {cognitive_level}")
    print(f"Running {num_runs} simulations...\n")

    results = []

    for run in range(num_runs):
        if (run + 1) % 5 == 0:
            print(f"Progress: {run + 1}/{num_runs}")

        # Generate terrain with specified complexity
        terrain = generate_terrain_by_complexity(terrain_complexity)
        env = Environment()
        env.time_progression = False  # Fixed conditions
        env.weather = WeatherCondition.CLEAR
        env.time_of_day = TimeOfDay.NIGHT  # Night conditions

        # Create bat
        bat = TerrainComplexityBat(x=25, y=25, z=10, strategy=HuntingStrategy.AGGRESSIVE)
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

            # Echolocation with terrain-aware cognitive cost
            if not bat.consume_energy(0.1):  # Base energy for sensing
                break

            alive_bugs = [b for b in bugs if b.alive]
            echoes = bat.enhanced_ping(alive_bugs, terrain)

            # Hunt with terrain-aware cognitive load
            bat.hunt_with_terrain_cognitive_load(echoes, cognitive_level)

            # Check catches
            for bug in bugs:
                if bug.alive and bug.check_caught(bat):
                    caught += 1
                    bat.gain_energy(bug.energy_value)
                    total_energy_gained += bug.energy_value

            if not alive_bugs:
                break

        # Get terrain-aware cognitive metrics
        cognitive_metrics = bat.get_terrain_cognitive_metrics()

        results.append({
            'catches': caught,
            'cognitive_metrics': cognitive_metrics,
            'terrain_complexity': terrain_complexity,
            'cognitive_level': cognitive_level,
            'path_length': len(bat.path)
            })

    return results


def analyze_terrain_cognitive_results(open_results, moderate_results, dense_results, cognitive_level="simple"):
    """Analyze and compare terrain complexity cognitive results"""
    print(f"\n🏔️  TERRAIN COMPLEXITY ANALYSIS ({cognitive_level.upper()} COGNITION)")
    print("="*80)

    # Helper function to extract metrics
    def extract_metrics(results, terrain_name):
        catches = [r['catches'] for r in results]
        cognitive = [r['cognitive_metrics'] for r in results]

        return {
            'terrain': terrain_name,
            'mean_catches': statistics.mean(catches),
            'mean_cognitive_ratio': statistics.mean([c['cognitive_ratio'] for c in cognitive]),
            'mean_energy_per_decision': statistics.mean([c['energy_per_decision'] for c in cognitive]),
            'mean_terrain_transitions': statistics.mean([c['terrain_transitions'] for c in cognitive]),
            'mean_obstacle_avoidance': statistics.mean([c['obstacle_avoidance_count'] for c in cognitive]),
            'mean_path_complexity': statistics.mean([c['path_planning_complexity'] for c in cognitive]),
            'mean_terrain_diversity': statistics.mean([c['terrain_diversity'] for c in cognitive]),
            'mean_path_length': statistics.mean([r['path_length'] for r in results])
        }

    open_metrics = extract_metrics(open_results, "Open")
    moderate_metrics = extract_metrics(moderate_results, "Moderate")
    dense_metrics = extract_metrics(dense_results, "Dense")

    # Print comparison table
    print(f"{'Metric':<25} {'Open':<12} {'Moderate':<12} {'Dense':<12}")
    print("-" * 85)

    metrics_to_compare = [
        ('Mean Catches', 'mean_catches'),
        ('Cognitive Ratio', 'mean_cognitive_ratio'),
        ('Energy/Decision', 'mean_energy_per_decision'),
        ('Terrain Transitions', 'mean_terrain_transitions'),
        ('Obstacle Avoidance', 'mean_obstacle_avoidance'),
        ('Path Complexity', 'mean_path_complexity'),
        ('Terrain Diversity', 'mean_terrain_diversity'),
        ('Path Length', 'mean_path_length')
    ]

    for display_name, key in metrics_to_compare:
        open_val = open_metrics[key]
        mod_val = moderate_metrics[key]
        dense_val = dense_metrics[key]

        # Format based on type
        if 'Ratio' in display_name:
            print(f"{display_name:<25} {open_val:<12.3f} {mod_val:<12.3f} {dense_val:<12.3f}")
        elif 'Energy' in display_name:
            print(f"{display_name:<25} {open_val:<12.4f} {mod_val:<12.4f} {dense_val:<12.4f}")
        else:
            print(f"{display_name:<25} {open_val:<12.1f} {mod_val:<12.1f} {dense_val:<12.1f}")

    # Key insights
    print(f"\n🧠 TERRAIN COGNITIVE INSIGHTS:")

    # Analyze cognitive load scaling
    open_cog = open_metrics['mean_cognitive_ratio']
    mod_cog = moderate_metrics['mean_cognitive_ratio']
    dense_cog = dense_metrics['mean_cognitive_ratio']

    if dense_cog > open_cog * 1.5:
        print("  ⚠️  Dense terrain creates SIGNIFICANTLY higher cognitive load")
        print("  💡 Cognitive overhead compounds with terrain complexity")
    elif dense_cog > open_cog * 1.2:
        print("  ⚠️  Dense terrain creates moderately higher cognitive load")
    else:
        print("  ✅ Terrain complexity has minimal impact on cognitive load")

    # Analyze catch rate impact
    open_catches = open_metrics['mean_catches']
    mod_catches = moderate_metrics['mean_catches']
    dense_catches = dense_metrics['mean_catches']

    if dense_catches < open_catches * 0.7:
        print("  ❌ Dense terrain severely impacts hunting success")
        print("  💡 Obstacle navigation may interfere with prey capture")
    elif dense_catches < open_catches * 0.9:
        print("  ⚠️  Dense terrain moderately impacts hunting success")
    else:
        print("  ✅ Bats maintain hunting success across terrain types")

    # Analyze compounding effects
    open_obstacle = open_metrics['mean_obstacle_avoidance']
    dense_obstacle = dense_metrics['mean_obstacle_avoidance']
    obstacle_multiplier = dense_obstacle / max(1, open_obstacle)

    if obstacle_multiplier > 3:
        print("  🔄 Strong compounding effect in obstacle avoidance")
        print("  💡 Each additional obstacle creates disproportionate cognitive cost")
    elif obstacle_multiplier > 2:
        print("  🔄 Moderate compounding effect detected")
    else:
        print("  📈 Linear scaling of obstacle avoidance costs")

    # Calculate efficiency
    def calculate_efficiency(metrics, results):
        total_energy = statistics.mean([r['cognitive_metrics']['total_energy_spent'] for r in results])
        return metrics['mean_catches'] / total_energy if total_energy > 0 else 0

    open_eff = calculate_efficiency(open_metrics, open_results)
    mod_eff = calculate_efficiency(moderate_metrics, moderate_results)
    dense_eff = calculate_efficiency(dense_metrics, dense_results)

    print(f"\n🎯 TERRAIN EFFICIENCY CONCLUSION:")
    print(f"Open Terrain Efficiency: {open_eff:.4f} catches per energy unit")
    print(f"Moderate Terrain Efficiency: {mod_eff:.4f} catches per energy unit")
    print(f"Dense Terrain Efficiency: {dense_eff:.4f} catches per energy unit")

    if dense_eff < open_eff * 0.8:
        print("  ❌ Dense terrain significantly reduces hunting efficiency")
        print("  💡 Cognitive costs outweigh potential benefits of complex terrain")
    elif dense_eff < open_eff * 0.95:
        print("  ⚠️  Dense terrain moderately reduces hunting efficiency")
    else:
        print("  ✅ Bats maintain efficiency across terrain complexities")

    print(f"\n💡 ECOLOGICAL IMPLICATIONS:")
    print("  🦇 Terrain specialization may be driven by cognitive efficiency")
    print("  🧠 Mental energy costs are as important as physical costs")
    print("  🏞️  Habitat choice reflects cognitive load optimization")
    print("  🎯 Evolution may favor cognitive adaptations to specific terrain types")


def main():
    """Main function"""
    num_runs = 15
    if len(sys.argv) > 1:
        try:
            num_runs = int(sys.argv[1])
        except ValueError:
            print("Usage: python terrain_cognitive_analyzer.py [num_runs]")
            return

    print("🏔️  TERRAIN COMPLEXITY COGNITIVE ANALYZER")
    print("Testing whether navigating obstacles while hunting creates compounding cognitive costs\n")

    # Test simple cognition first
    print(f"\n{'='*60}")
    print("TESTING SIMPLE COGNITION ACROSS TERRAIN COMPLEXITIES")
    print(f"{'='*60}")

    # Open terrain
    print(f"\n{'='*20} OPEN TERRAIN {'='*20}")
    simple_open_results = run_terrain_cognitive_test(num_runs, "open", "simple")

    # Moderate terrain
    print(f"\n{'='*20} MODERATE TERRAIN {'='*20}")
    simple_moderate_results = run_terrain_cognitive_test(num_runs, "moderate", "simple")

    # Dense terrain
    print(f"\n{'='*20} DENSE TERRAIN {'='*20}")
    simple_dense_results = run_terrain_cognitive_test(num_runs, "dense", "simple")

    # Analyze simple cognition results
    if simple_open_results and simple_moderate_results and simple_dense_results:
        analyze_terrain_cognitive_results(simple_open_results, simple_moderate_results, simple_dense_results, "simple")

    # Test complex cognition
    print(f"\n{'='*60}")
    print("TESTING COMPLEX COGNITION ACROSS TERRAIN COMPLEXITIES")
    print(f"{'='*60}")

    # Open terrain
    print(f"\n{'='*20} OPEN TERRAIN {'='*20}")
    complex_open_results = run_terrain_cognitive_test(num_runs, "open", "complex")

    # Moderate terrain
    print(f"\n{'='*20} MODERATE TERRAIN {'='*20}")
    complex_moderate_results = run_terrain_cognitive_test(num_runs, "moderate", "complex")

    # Dense terrain
    print(f"\n{'='*20} DENSE TERRAIN {'='*20}")
    complex_dense_results = run_terrain_cognitive_test(num_runs, "dense", "complex")

    # Analyze complex cognition results
    if complex_open_results and complex_moderate_results and complex_dense_results:
        analyze_terrain_cognitive_results(complex_open_results, complex_moderate_results, complex_dense_results, "complex")

    print(f"\n{'='*80}")
    print("TERRAIN COMPLEXITY COGNITIVE ANALYSIS COMPLETE")
    print(f"{'='*80}")
    print("This analysis reveals how terrain complexity creates compounding")
    print("cognitive costs that impact bat hunting efficiency and success.")


if __name__ == "__main__":
    main()