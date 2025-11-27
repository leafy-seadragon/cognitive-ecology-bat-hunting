#!/usr/bin/env python3
"""
3D Bat Hunt Simulation with Biological Realism
Features 3D movement, energy modeling, diverse bug types, and environmental factors.
"""

import math
import random
from enum import Enum

SPEED_OF_SOUND = 343  # m/s (air)
GRID_SIZE = 50  # 50x50x20 3D grid
ALTITUDE_RANGE = 20  # Maximum altitude
TICK_DURATION = 0.01  # seconds per tick

# Enhanced parameters
BAT_SPEED = 3  # units per tick
BAT_FOV = 180  # degrees (wide field of view)
BAT_RANGE = 40  # units (detection range)
CATCH_RADIUS = 4  # units
MAX_ENERGY = 100  # Maximum energy
ENERGY_PER_MOVE = 0.5  # Energy cost per movement
ENERGY_PER_ECHOLOCATION = 0.1  # Energy cost for echolocation
ENERGY_GAIN_PER_CATCH = 20  # Energy gained from catching prey


class BugType(Enum):
    MOTH = "moth"  # Slow, erratic movement
    MOSQUITO = "mosquito"  # Fast, small, hard to catch
    BEETLE = "beetle"  # Slow, predictable, high energy
    FLY = "fly"  # Medium speed, evasive maneuvers


class TerrainType(Enum):
    OPEN = "open"  # No obstacles
    FOREST = "forest"  # Trees block movement and echolocation
    CAVE = "cave"  # Confined spaces, echolocation echoes
    WATER = "water"  # Bugs avoid, bats can fly over


class Ent:
    def __init__(self, x, y, z, tag="object"):
        self.x = x
        self.y = y
        self.z = z  # Altitude
        self.tag = tag

    def pos(self):
        return (self.x, self.y, self.z)

    def move(self, dx, dy, dz=0):
        """Move entity, staying within grid bounds"""
        self.x = max(0, min(GRID_SIZE - 1, self.x + dx))
        self.y = max(0, min(GRID_SIZE - 1, self.y + dy))
        self.z = max(0, min(ALTITUDE_RANGE - 1, self.z + dz))


class Bat(Ent):
    def __init__(self, x, y, z, face=(1, 0, 0), fov=BAT_FOV, range=BAT_RANGE):
        super().__init__(x, y, z, tag="bat")
        self.face = face  # 3D facing direction
        self.fov = fov
        self.range = range
        self.path = [(x, y, z)]
        self.energy = MAX_ENERGY
        self.catches = 0
        self.hunting_strategy = "aggressive"  # or "conservative", "opportunistic"
        
    def ping(self, ents, terrain):
        """3D echolocation with terrain interference"""
        echoes = []
        for e in ents:
            if e is self:
                continue

            dx = e.x - self.x
            dy = e.y - self.y
            dz = e.z - self.z
            dist = math.hypot(dx, dy, dz)

            if dist > self.range:
                continue

            # Check terrain interference
            terrain_interference = self.check_terrain_interference(self.x, self.y, e.x, e.y, terrain)
            if terrain_interference > 0.8:  # Strong interference
                continue

            # 3D angle calculation
            face_magnitude = math.sqrt(self.face[0]**2 + self.face[1]**2 + self.face[2]**2)
            if face_magnitude > 0:
                cos_angle = (dx * self.face[0] + dy * self.face[1] + dz * self.face[2]) / (dist * face_magnitude)
                cos_angle = max(-1, min(1, cos_angle))
                angle = math.degrees(math.acos(cos_angle))
            else:
                angle = 0

            if angle > self.fov / 2:
                continue

            delay = (2 * dist) / SPEED_OF_SOUND
            intense = (1 / (dist ** 2 + 1e-5)) * (1 - terrain_interference)

            echoes.append({
                "targ": e.tag,
                "pos": e.pos(),
                "dist": dist,
                "edelay": delay,
                "intense": intense,
                "direction": (dx, dy, dz),
                "type": getattr(e, 'bug_type', 'unknown')
            })

        return sorted(echoes, key=lambda x: x["edelay"])

    def check_terrain_interference(self, x1, y1, x2, y2, terrain):
        """Check if terrain interferes with echolocation"""
        # Simple line-of-sight check
        steps = int(max(abs(x2 - x1), abs(y2 - y1)))
        if steps == 0:
            return 0
        
        for i in range(1, steps):
            t = i / steps
            x = int(x1 + t * (x2 - x1))
            y = int(y1 + t * (y2 - y1))
            
            if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
                terrain_type = terrain[y][x]
                if terrain_type == TerrainType.FOREST:
                    return 0.9  # Strong interference
                elif terrain_type == TerrainType.CAVE:
                    return 0.3  # Some interference (echoes)
        
        return 0

    def hunt(self, echoes):
        """3D hunting with energy management"""
        if not echoes:
            # No echoes - move in current direction
            self.move(self.face[0] * BAT_SPEED, self.face[1] * BAT_SPEED, self.face[2] * BAT_SPEED)
            return

        # Choose target based on strategy and bug type
        target = self.select_target(echoes)
        
        dx, dy, dz = target["direction"]
        dist = target["dist"]

        # Normalize direction
        norm = math.hypot(dx, dy, dz)
        if norm > 0:
            dx, dy, dz = dx / norm, dy / norm, dz / norm

        # Update facing direction
        self.face = (dx, dy, dz)

        # Move toward target with altitude adjustment
        self.move(dx * BAT_SPEED, dy * BAT_SPEED, dz * BAT_SPEED)
        self.path.append((self.x, self.y, self.z))

    def select_target(self, echoes):
        """Select target based on hunting strategy"""
        if self.hunting_strategy == "aggressive":
            # Target closest prey
            return echoes[0]
        elif self.hunting_strategy == "conservative":
            # Target easiest prey (larger, slower)
            for echo in echoes:
                if echo["type"] in [BugType.BEETLE.value, BugType.MOTH.value]:
                    return echo
            return echoes[0]
        else:  # opportunistic
            # Target highest energy prey
            energy_values = {
                BugType.BEETLE.value: 30,
                BugType.MOTH.value: 20,
                BugType.FLY.value: 15,
                BugType.MOSQUITO.value: 10
            }
            return max(echoes, key=lambda e: energy_values.get(e["type"], 10))

    def consume_energy(self, amount):
        """Consume energy for actions"""
        self.energy = max(0, self.energy - amount)
        return self.energy > 0

    def gain_energy(self, amount):
        """Gain energy from catching prey"""
        self.energy = min(MAX_ENERGY, self.energy + amount)

    def is_exhausted(self):
        """Check if bat is exhausted"""
        return self.energy <= 0


class Bug(Ent):
    def __init__(self, x, y, z, bug_type=BugType.MOTH):
        super().__init__(x, y, z, tag="bug")
        self.bug_type = bug_type
        self.alive = True
        self.speed = self.get_speed()
        self.energy_value = self.get_energy_value()
        self.evasion_skill = self.get_evasion_skill()

    def get_speed(self):
        """Get movement speed based on bug type"""
        speeds = {
            BugType.MOTH: 0.3,
            BugType.MOSQUITO: 0.8,
            BugType.BEETLE: 0.2,
            BugType.FLY: 0.5
        }
        return speeds.get(self.bug_type, 0.5)

    def get_energy_value(self):
        """Get energy value when caught"""
        values = {
            BugType.MOTH: 20,
            BugType.MOSQUITO: 10,
            BugType.BEETLE: 30,
            BugType.FLY: 15
        }
        return values.get(self.bug_type, 15)

    def get_evasion_skill(self):
        """Get evasion skill (0-1)"""
        skills = {
            BugType.MOTH: 0.3,
            BugType.MOSQUITO: 0.8,
            BugType.BEETLE: 0.1,
            BugType.FLY: 0.6
        }
        return skills.get(self.bug_type, 0.5)

    def move(self, bat_pos=None):
        """Bug movement with type-specific behaviors"""
        if not self.alive:
            return

        if self.bug_type == BugType.MOTH:
            self.moth_movement()
        elif self.bug_type == BugType.MOSQUITO:
            self.mosquito_movement(bat_pos)
        elif self.bug_type == BugType.BEETLE:
            self.beetle_movement()
        elif self.bug_type == BugType.FLY:
            self.fly_movement(bat_pos)

    def moth_movement(self):
        """Erratic, fluttering movement"""
        dx = random.uniform(-self.speed, self.speed)
        dy = random.uniform(-self.speed, self.speed)
        dz = random.uniform(-self.speed/2, self.speed/2)  # Less vertical movement
        super().move(dx, dy, dz)

    def mosquito_movement(self, bat_pos):
        """Fast, evasive movement when bat is near"""
        if bat_pos:
            dist = math.hypot(self.x - bat_pos[0], self.y - bat_pos[1], self.z - bat_pos[2])
            if dist < 15:  # Bat nearby - evade!
                # Move away from bat
                dx = self.x - bat_pos[0]
                dy = self.y - bat_pos[1]
                dz = self.z - bat_pos[2]
                norm = math.hypot(dx, dy, dz)
                if norm > 0:
                    dx, dy, dz = dx/norm * self.speed, dy/norm * self.speed, dz/norm * self.speed
                else:
                    dx = random.uniform(-self.speed, self.speed)
                    dy = random.uniform(-self.speed, self.speed)
                    dz = random.uniform(-self.speed/2, self.speed/2)
            else:
                dx = random.uniform(-self.speed, self.speed)
                dy = random.uniform(-self.speed, self.speed)
                dz = random.uniform(-self.speed/2, self.speed/2)
        else:
            dx = random.uniform(-self.speed, self.speed)
            dy = random.uniform(-self.speed, self.speed)
            dz = random.uniform(-self.speed/2, self.speed/2)

        super().move(dx, dy, dz)

    def beetle_movement(self):
        """Slow, predictable movement"""
        dx = random.uniform(-self.speed, self.speed)
        dy = random.uniform(-self.speed, self.speed)
        dz = 0  # Beetles stay near ground
        super().move(dx, dy, dz)

    def fly_movement(self, bat_pos):
        """Evasive maneuvers with quick direction changes"""
        if bat_pos and random.random() < 0.3:  # 30% chance of evasive maneuver
            # Quick direction change
            dx = random.uniform(-self.speed*2, self.speed*2)
            dy = random.uniform(-self.speed*2, self.speed*2)
            dz = random.uniform(-self.speed, self.speed)
        else:
            dx = random.uniform(-self.speed, self.speed)
            dy = random.uniform(-self.speed, self.speed)
            dz = random.uniform(-self.speed/2, self.speed/2)
        
        super().move(dx, dy, dz)

    def check_caught(self, bat, catch_radius=CATCH_RADIUS):
        """Check if caught with evasion skill"""
        dist = math.hypot(self.x - bat.x, self.y - bat.y, self.z - bat.z)
        
        # Evasion roll
        if dist < catch_radius:
            evasion_roll = random.random()
            if evasion_roll > self.evasion_skill:  # Failed to evade
                self.alive = False
                return True
        return False


def generate_terrain():
    """Generate terrain with different zones"""
    terrain = [[TerrainType.OPEN for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    
    # Add forest patches
    for _ in range(3):
        cx, cy = random.randint(5, GRID_SIZE-5), random.randint(5, GRID_SIZE-5)
        radius = random.randint(3, 6)
        for x in range(max(0, cx-radius), min(GRID_SIZE, cx+radius)):
            for y in range(max(0, cy-radius), min(GRID_SIZE, cy+radius)):
                if math.hypot(x-cx, y-cy) <= radius:
                    terrain[y][x] = TerrainType.FOREST
    
    # Add cave area
    cave_x, cave_y = random.randint(10, 30), random.randint(10, 30)
    for x in range(cave_x, min(cave_x + 8, GRID_SIZE)):
        for y in range(cave_y, min(cave_y + 8, GRID_SIZE)):
            terrain[y][x] = TerrainType.CAVE
    
    # Add water area
    water_x, water_y = random.randint(30, 45), random.randint(30, 45)
    for x in range(water_x, min(water_x + 10, GRID_SIZE)):
        for y in range(water_y, min(water_y + 10, GRID_SIZE)):
            terrain[y][x] = TerrainType.WATER
    
    return terrain


def tbugs_3d(n, terrain):
    """Generate 3D bugs with diverse types"""
    bugs = []
    bug_types = list(BugType)
    
    for _ in range(n):
        # Find valid spawn position
        attempts = 0
        while attempts < 50:
            x = random.randint(0, GRID_SIZE - 1)
            y = random.randint(0, GRID_SIZE - 1)
            z = random.randint(1, ALTITUDE_RANGE - 1)  # Bugs don't spawn on ground
            
            # Don't spawn in water
            if terrain[y][x] != TerrainType.WATER:
                bug_type = random.choice(bug_types)
                bugs.append(Bug(x, y, z, bug_type))
                break
            attempts += 1
    
    return bugs


def run_sim_3d(ticks=200):
    """Run 3D simulation with biological realism"""
    # Generate terrain
    terrain = generate_terrain()
    
    # Initialize bat at medium altitude
    bat = Bat(x=25, y=25, z=10, face=(1, 0, 0))
    bugs = tbugs_3d(8, terrain)  # More bugs in 3D space

    caught = 0
    total_energy_gained = 0

    print(f"Terrain: {sum(row.count(TerrainType.FOREST) for row in terrain)} forest, "
          f"{sum(row.count(TerrainType.CAVE) for row in terrain)} cave, "
          f"{sum(row.count(TerrainType.WATER) for row in terrain)} water tiles")
    
    bug_type_counts = {}
    for bug in bugs:
        bug_type_counts[bug.bug_type] = bug_type_counts.get(bug.bug_type, 0) + 1
    print(f"Bug types: {bug_type_counts}")

    for t in range(ticks):
        # Check energy
        if bat.is_exhausted():
            print(f"\nBat exhausted at tick {t}!")
            break

        # Bugs move
        for bug in bugs:
            if bug.alive:
                bug.move(bat.pos())

        # Bat echolocates (costs energy)
        if not bat.consume_energy(ENERGY_PER_ECHOLOCATION):
            break
            
        alive_bugs = [b for b in bugs if b.alive]
        echoes = bat.ping(alive_bugs, terrain)

        # Bat hunts (costs energy)
        if echoes:
            bat.hunt(echoes)
            if not bat.consume_energy(ENERGY_PER_MOVE):
                break

        # Check catches
        for bug in bugs:
            if bug.alive and bug.check_caught(bat):
                caught += 1
                bat.catches += 1
                bat.gain_energy(bug.energy_value)
                total_energy_gained += bug.energy_value
                print(f"Tick {t}: Bat caught {bug.bug_type.value} at {bug.pos()}! "
                      f"Energy: {bat.energy:.1f}")

        if not alive_bugs:
            print(f"\nAll bugs caught by tick {t}!")
            break

    print(f"\n3D Simulation complete:")
    print(f"Caught: {caught}/{len(bugs)} bugs")
    print(f"Energy remaining: {bat.energy:.1f}/{MAX_ENERGY}")
    print(f"Total energy gained: {total_energy_gained}")
    print(f"Net energy: {total_energy_gained - (MAX_ENERGY - bat.energy):.1f}")
    print(f"Bat traveled {len(bat.path)} positions")
    print(f"Final bat position: {bat.pos()}")

    return bat, bugs, terrain


if __name__ == "__main__":
    print("=== 3D BAT HUNT SIMULATION WITH BIOLOGICAL REALISM ===\n")
    print("Features:")
    print("  🌍 3D movement (x, y, z coordinates)")
    print("  ⚡ Energy management system")
    print("  🐛 Diverse bug types (moth, mosquito, beetle, fly)")
    print("  🗺️  Environmental terrain (forest, cave, water)")
    print("  🧠 Adaptive hunting strategies")
    print()
    
    bat, bugs, terrain = run_sim_3d(ticks=200)

    print(f"\nBat's 3D path (first 10 positions):")
    for i, pos in enumerate(bat.path[:10]):
        print(f"  {i}: {pos}")