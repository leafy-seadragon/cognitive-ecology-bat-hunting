#!/usr/bin/env python3
"""
Advanced Bat Hunt Simulation with Multiple Strategies and Dynamic Environments
Features adaptive hunting strategies, weather systems, and time-based conditions.
"""

import math
import random
from enum import Enum
from bat_hunt_3d import (
    Ent, Bat, Bug, BugType, TerrainType, 
    generate_terrain, tbugs_3d, SPEED_OF_SOUND, GRID_SIZE, ALTITUDE_RANGE,
    BAT_SPEED, BAT_FOV, BAT_RANGE, CATCH_RADIUS, MAX_ENERGY,
    ENERGY_PER_MOVE, ENERGY_PER_ECHOLOCATION, ENERGY_GAIN_PER_CATCH
)


class HuntingStrategy(Enum):
    AGGRESSIVE = "aggressive"  # Target closest prey, high energy expenditure
    CONSERVATIVE = "conservative"  # Target easy prey, conserve energy
    OPPORTUNISTIC = "opportunistic"  # Target highest energy prey
    PATROLLING = "patrolling"  # Systematic area coverage
    AMBUSH = "ambush"  # Wait for prey to come close
    ADAPTIVE = "adaptive"  # Switch strategies based on conditions


class WeatherCondition(Enum):
    CLEAR = "clear"  # Normal conditions
    RAIN = "rain"  # Reduced echolocation range
    WIND = "wind"  # Affects movement and sound
    FOG = "fog"  # Heavily reduced echolocation
    STORM = "storm"  # Combined adverse conditions


class TimeOfDay(Enum):
    DAWN = "dawn"  # High insect activity
    DAY = "day"  # Low insect activity, bats rest
    DUSK = "dusk"  # Peak hunting time
    NIGHT = "night"  # Normal hunting conditions


class AdvancedBat(Bat):
    def __init__(self, x, y, z, strategy=HuntingStrategy.ADAPTIVE):
        super().__init__(x, y, z)
        self.strategy = strategy
        self.strategy_performance = {s: 0 for s in HuntingStrategy}
        self.strategy_switches = 0
        self.patrol_waypoints = []
        self.ambush_position = None
        self.ambush_patience = 0
        self.hunting_history = []
        self.energy_efficiency_threshold = 0.3
        
    def select_target(self, echoes, weather, time_of_day, energy_level):
        """Advanced target selection based on strategy and conditions"""
        if not echoes:
            return None
            
        # Apply environmental modifiers
        echoes = self.apply_environmental_filters(echoes, weather, time_of_day)
        
        if self.strategy == HuntingStrategy.AGGRESSIVE:
            return self.aggressive_strategy(echoes)
        elif self.strategy == HuntingStrategy.CONSERVATIVE:
            return self.conservative_strategy(echoes)
        elif self.strategy == HuntingStrategy.OPPORTUNISTIC:
            return self.opportunistic_strategy(echoes)
        elif self.strategy == HuntingStrategy.PATROLLING:
            return self.patrolling_strategy(echoes)
        elif self.strategy == HuntingStrategy.AMBUSH:
            return self.ambush_strategy(echoes)
        elif self.strategy == HuntingStrategy.ADAPTIVE:
            return self.adaptive_strategy(echoes, weather, time_of_day, energy_level)
        
        return echoes[0]  # Fallback
    
    def apply_environmental_filters(self, echoes, weather, time_of_day):
        """Apply environmental filtering to echoes"""
        filtered_echoes = []
        
        for echo in echoes:
            # Weather effects
            if weather == WeatherCondition.RAIN:
                # Rain reduces detection of small prey
                if echo["type"] == BugType.MOSQUITO.value and random.random() < 0.3:
                    continue
            elif weather == WeatherCondition.FOG:
                # Fog severely reduces range
                if echo["dist"] > self.range * 0.3:
                    continue
            elif weather == WeatherCondition.WIND:
                # Wind affects small, flying insects
                if echo["type"] in [BugType.MOSQUITO.value, BugType.FLY.value] and random.random() < 0.2:
                    continue
            
            # Time of day effects
            if time_of_day == TimeOfDay.DAY:
                # Most insects hide during day
                if echo["type"] != BugType.BEETLE.value and random.random() < 0.5:
                    continue
            elif time_of_day == TimeOfDay.DAWN or time_of_day == TimeOfDay.DUSK:
                # Peak insect activity - all prey more visible
                pass  # No filtering
            elif time_of_day == TimeOfDay.NIGHT:
                # Normal conditions
                pass
            
            filtered_echoes.append(echo)
        
        return filtered_echoes
    
    def aggressive_strategy(self, echoes):
        """Target closest prey, move quickly"""
        return echoes[0]
    
    def conservative_strategy(self, echoes):
        """Target easiest prey, conserve energy"""
        # Prefer beetles and moths (slower, easier to catch)
        for echo in echoes:
            if echo["type"] in [BugType.BEETLE.value, BugType.MOTH.value]:
                return echo
        return echoes[0]
    
    def opportunistic_strategy(self, echoes):
        """Target highest energy prey"""
        energy_values = {
            BugType.BEETLE.value: 30,
            BugType.MOTH.value: 20,
            BugType.FLY.value: 15,
            BugType.MOSQUITO.value: 10
        }
        return max(echoes, key=lambda e: energy_values.get(e["type"], 10))
    
    def patrolling_strategy(self, echoes):
        """Systematic area coverage"""
        if not self.patrol_waypoints:
            self.generate_patrol_waypoints()
        
        # Move toward next waypoint unless prey is very close
        if echoes and echoes[0]["dist"] < 10:
            return echoes[0]
        
        # Continue patrol
        if self.patrol_waypoints:
            target_waypoint = self.patrol_waypoints[0]
            dx = target_waypoint[0] - self.x
            dy = target_waypoint[1] - self.y
            dz = target_waypoint[2] - self.z
            
            dist = math.hypot(dx, dy, dz)
            if dist < 5:  # Reached waypoint
                self.patrol_waypoints.pop(0)
            
            # Return fake echo for waypoint
            return {
                "direction": (dx, dy, dz),
                "dist": dist,
                "type": "waypoint"
            }
        
        return echoes[0] if echoes else None
    
    def ambush_strategy(self, echoes):
        """Wait for prey to come close"""
        if not self.ambush_position:
            # Choose ambush spot (elevated position near bug activity)
            self.ambush_position = (random.randint(10, 40), random.randint(10, 40), random.randint(10, 15))
            self.ambush_patience = random.randint(20, 50)
        
        # Move to ambush position
        dx = self.ambush_position[0] - self.x
        dy = self.ambush_position[1] - self.y
        dz = self.ambush_position[2] - self.z
        dist_to_ambush = math.hypot(dx, dy, dz)
        
        if dist_to_ambush > 2:
            # Move to ambush spot
            return {
                "direction": (dx, dy, dz),
                "dist": dist_to_ambush,
                "type": "ambush_position"
            }
        
        # At ambush position - wait for close prey
        close_prey = [e for e in echoes if e["dist"] < 8]
        if close_prey:
            return close_prey[0]
        
        self.ambush_patience -= 1
        if self.ambush_patience <= 0:
            # Give up on ambush, choose new spot
            self.ambush_position = None
        
        return None
    
    def adaptive_strategy(self, echoes, weather, time_of_day, energy_level):
        """Switch strategies based on conditions and performance"""
        # Evaluate current conditions
        conditions = self.evaluate_conditions(weather, time_of_day, energy_level, len(echoes))
        
        # Choose best strategy for conditions
        if conditions["energy_low"]:
            return self.conservative_strategy(echoes)
        elif conditions["prey_abundant"]:
            return self.aggressive_strategy(echoes)
        elif conditions["poor_visibility"]:
            return self.ambush_strategy(echoes)
        elif conditions["optimal_conditions"]:
            return self.opportunistic_strategy(echoes)
        else:
            return self.patrolling_strategy(echoes)
    
    def evaluate_conditions(self, weather, time_of_day, energy_level, prey_count):
        """Evaluate current hunting conditions"""
        return {
            "energy_low": energy_level < 30,
            "prey_abundant": prey_count > 4,
            "poor_visibility": weather in [WeatherCondition.FOG, WeatherCondition.STORM],
            "optimal_conditions": (weather == WeatherCondition.CLEAR and 
                                time_of_day in [TimeOfDay.DUSK, TimeOfDay.DAWN] and
                                energy_level > 60)
        }
    
    def generate_patrol_waypoints(self):
        """Generate systematic patrol waypoints"""
        # Create a grid patrol pattern
        for x in range(10, 41, 10):
            for y in range(10, 41, 10):
                for z in [5, 10, 15]:  # Multiple altitudes
                    self.patrol_waypoints.append((x, y, z))
        random.shuffle(self.patrol_waypoints)
    
    def update_strategy_performance(self, strategy, success):
        """Track strategy performance"""
        if success:
            self.strategy_performance[strategy] += 1
    
    def switch_strategy(self, new_strategy):
        """Switch to a new hunting strategy"""
        if new_strategy != self.strategy:
            self.strategy = new_strategy
            self.strategy_switches += 1
            self.patrol_waypoints = []  # Reset patrol waypoints
            self.ambush_position = None  # Reset ambush position


class Environment:
    def __init__(self):
        self.weather = WeatherCondition.CLEAR
        self.time_of_day = TimeOfDay.NIGHT
        self.tick_count = 0
        self.weather_duration = 0
        self.time_progression = True
        
    def update(self):
        """Update environmental conditions"""
        self.tick_count += 1
        
        # Update weather (changes every 50-100 ticks)
        self.weather_duration += 1
        if self.weather_duration > random.randint(50, 100):
            self.change_weather()
            self.weather_duration = 0
        
        # Update time of day (full cycle every 200 ticks)
        if self.time_progression:
            time_cycle = (self.tick_count // 50) % 4
            time_mapping = [TimeOfDay.NIGHT, TimeOfDay.DAWN, TimeOfDay.DAY, TimeOfDay.DUSK]
            self.time_of_day = time_mapping[time_cycle]
    
    def change_weather(self):
        """Randomly change weather conditions"""
        weather_weights = {
            WeatherCondition.CLEAR: 0.4,
            WeatherCondition.RAIN: 0.2,
            WeatherCondition.WIND: 0.2,
            WeatherCondition.FOG: 0.1,
            WeatherCondition.STORM: 0.1
        }
        
        self.weather = random.choices(
            list(weather_weights.keys()),
            weights=list(weather_weights.values())
        )[0]
    
    def get_environmental_modifiers(self):
        """Get current environmental modifiers"""
        modifiers = {
            "echolocation_range": 1.0,
            "movement_speed": 1.0,
            "energy_cost": 1.0,
            "prey_activity": 1.0
        }
        
        # Weather effects
        if self.weather == WeatherCondition.RAIN:
            modifiers["echolocation_range"] = 0.8
            modifiers["energy_cost"] = 1.2
        elif self.weather == WeatherCondition.WIND:
            modifiers["movement_speed"] = 0.9
            modifiers["energy_cost"] = 1.3
        elif self.weather == WeatherCondition.FOG:
            modifiers["echolocation_range"] = 0.3
        elif self.weather == WeatherCondition.STORM:
            modifiers["echolocation_range"] = 0.5
            modifiers["movement_speed"] = 0.7
            modifiers["energy_cost"] = 1.5
        
        # Time of day effects
        if self.time_of_day == TimeOfDay.DAWN:
            modifiers["prey_activity"] = 1.5
        elif self.time_of_day == TimeOfDay.DAY:
            modifiers["prey_activity"] = 0.3
        elif self.time_of_day == TimeOfDay.DUSK:
            modifiers["prey_activity"] = 2.0
        elif self.time_of_day == TimeOfDay.NIGHT:
            modifiers["prey_activity"] = 1.0
        
        return modifiers


def run_advanced_simulation(ticks=200, strategy=HuntingStrategy.ADAPTIVE, 
                         dynamic_environment=True):
    """Run advanced simulation with strategies and environment"""
    # Initialize environment
    env = Environment()
    env.time_progression = dynamic_environment
    
    # Generate terrain
    terrain = generate_terrain()
    
    # Initialize advanced bat
    bat = AdvancedBat(x=25, y=25, z=10, strategy=strategy)
    
    # Generate bugs (more diverse in advanced simulation)
    bugs = tbugs_3d(10, terrain)  # More bugs for strategy testing

    caught = 0
    total_energy_gained = 0
    strategy_changes = 0

    print(f"Strategy: {strategy.value}")
    print(f"Dynamic Environment: {dynamic_environment}")
    print(f"Initial Weather: {env.weather.value}")
    print(f"Initial Time: {env.time_of_day.value}")

    for t in range(ticks):
        # Update environment
        if dynamic_environment:
            env.update()
            
            # Print environmental changes
            if t % 25 == 0:
                modifiers = env.get_environmental_modifiers()
                print(f"Tick {t}: {env.weather.value}, {env.time_of_day.value} - "
                      f"Activity: {modifiers['prey_activity']:.1f}x, "
                      f"Range: {modifiers['echolocation_range']:.1f}x")

        # Check energy
        if bat.is_exhausted():
            print(f"\nBat exhausted at tick {t}!")
            break

        # Bugs move (affected by environment)
        modifiers = env.get_environmental_modifiers()
        for bug in bugs:
            if bug.alive:
                # Environmental effects on bug behavior
                if modifiers["prey_activity"] < 0.5 and random.random() < 0.3:
                    continue  # Bug is inactive
                bug.move(bat.pos())

        # Bat echolocates (affected by environment)
        echo_cost = ENERGY_PER_ECHOLOCATION * modifiers["energy_cost"]
        if not bat.consume_energy(echo_cost):
            break
            
        alive_bugs = [b for b in bugs if b.alive]
        
        # Apply environmental range modifier
        original_range = bat.range
        bat.range = int(bat.range * modifiers["echolocation_range"])
        echoes = bat.ping(alive_bugs, terrain)
        bat.range = original_range

        # Advanced hunting with strategy
        target = bat.select_target(echoes, env.weather, env.time_of_day, bat.energy)
        
        if target:
            # Apply movement speed modifier
            original_speed = BAT_SPEED
            current_speed = BAT_SPEED * modifiers["movement_speed"]
            
            # Hunt the target
            dx, dy, dz = target["direction"]
            dist = target["dist"]
            norm = math.hypot(dx, dy, dz) if dist > 0 else 1
            dx, dy, dz = dx/norm, dy/norm, dz/norm
            
            bat.face = (dx, dy, dz)
            bat.move(dx * current_speed, dy * current_speed, dz * current_speed)
            bat.path.append((bat.x, bat.y, bat.z))
            
            # Energy cost for movement
            move_cost = ENERGY_PER_MOVE * modifiers["energy_cost"]
            if not bat.consume_energy(move_cost):
                break

        # Check catches
        catches_this_tick = 0
        for bug in bugs:
            if bug.alive and bug.check_caught(bat):
                caught += 1
                catches_this_tick += 1
                bat.catches += 1
                bat.gain_energy(bug.energy_value)
                total_energy_gained += bug.energy_value
                
                # Update strategy performance
                bat.update_strategy_performance(bat.strategy, True)
                
                print(f"Tick {t}: {bat.strategy.value.title()} strategy caught "
                      f"{bug.bug_type.value} at {bug.pos()}! "
                      f"Energy: {bat.energy:.1f}")

        if not alive_bugs:
            print(f"\nAll bugs caught by tick {t}!")
            break

    print(f"\nAdvanced Simulation Complete:")
    print(f"Strategy: {bat.strategy.value}")
    print(f"Strategy switches: {bat.strategy_switches}")
    print(f"Caught: {caught}/{len(bugs)} bugs")
    print(f"Energy remaining: {bat.energy:.1f}/{MAX_ENERGY}")
    print(f"Total energy gained: {total_energy_gained}")
    print(f"Net energy: {total_energy_gained - (MAX_ENERGY - bat.energy):.1f}")
    print(f"Bat traveled {len(bat.path)} positions")
    print(f"Final position: {bat.pos()}")

    return bat, bugs, terrain, env


if __name__ == "__main__":
    print("=== ADVANCED BAT HUNT SIMULATION ===\n")
    print("Features:")
    print("  🧠 Multiple hunting strategies (aggressive, conservative, opportunistic, patrolling, ambush)")
    print("  🌦️  Dynamic weather system (clear, rain, wind, fog, storm)")
    print("  🌅 Time of day cycles (dawn, day, dusk, night)")
    print("  🔄 Adaptive strategy switching")
    print("  📊 Environmental modifiers affecting behavior")
    print()
    
    # Test different strategies
    strategies_to_test = [
        HuntingStrategy.ADAPTIVE,
        HuntingStrategy.AGGRESSIVE,
        HuntingStrategy.CONSERVATIVE,
        HuntingStrategy.PATROLLING
    ]
    
    for strategy in strategies_to_test:
        print(f"\n{'='*60}")
        print(f"TESTING {strategy.value.upper()} STRATEGY")
        print(f"{'='*60}")
        
        bat, bugs, terrain, env = run_advanced_simulation(
            ticks=100, 
            strategy=strategy, 
            dynamic_environment=True
        )
        
        input("Press Enter to continue to next strategy...")
    
    print(f"\n{'='*60}")
    print("STRATEGY COMPARISON COMPLETE")
    print(f"{'='*60}")