"""
Enemy Module - Enemy entities that threaten the colony
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List
from enum import Enum, auto
import math
import random

from core.config import get_config


class EnemyType(Enum):
    """Types of enemies."""
    GRASSHOPPER = auto()
    CENTIPEDE = auto()
    SPIDER = auto()


class EnemyState(Enum):
    """States for enemy behavior."""
    WANDERING = auto()
    HUNTING = auto()
    ATTACKING = auto()
    FLEEING = auto()
    DEAD = auto()


@dataclass
class Enemy:
    """
    Base class for enemy entities.
    
    Enemies spawn on the surface and threaten the colony.
    
    Attributes:
        enemy_type: Type of this enemy
        x: X position in world coordinates
        y: Y position in world coordinates
        health: Current health points
        max_health: Maximum health points
        speed: Movement speed
        damage: Damage dealt per attack
        attack_range: Range for attacks
        state: Current behavioral state
        target: Current target position or entity
        is_alive: Whether this enemy is alive
    """
    
    enemy_type: EnemyType = EnemyType.GRASSHOPPER
    x: float = 0.0
    y: float = 0.0
    health: int = 50
    max_health: int = 50
    speed: float = 3.0
    damage: int = 15
    attack_range: float = 2.0
    state: EnemyState = EnemyState.WANDERING
    target: Optional[Tuple[float, float]] = None
    is_alive: bool = True
    
    # Unique ID for tracking
    _id: int = field(default_factory=lambda: random.randint(0, 1000000))
    
    # Attack cooldown
    attack_cooldown: float = 0.0
    attack_delay: float = 1.0  # Seconds between attacks
    
    # Wander behavior
    wander_target: Optional[Tuple[float, float]] = None
    wander_timer: float = 0.0
    
    def update(self, dt: float) -> None:
        """
        Update enemy state each frame.
        
        Args:
            dt: Delta time in seconds
        """
        if not self.is_alive:
            return
        
        # Update cooldowns
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt
        
        # Update wander timer
        self.wander_timer -= dt
        
        # State-based behavior
        if self.state == EnemyState.WANDERING:
            self._wander_behavior(dt)
        elif self.state == EnemyState.HUNTING:
            self._hunt_behavior(dt)
        elif self.state == EnemyState.FLEEING:
            self._flee_behavior(dt)
    
    def _wander_behavior(self, dt: float) -> None:
        """Random wandering on surface."""
        if self.wander_timer <= 0 or self.wander_target is None:
            # Pick new wander target
            self._pick_wander_target()
            self.wander_timer = random.uniform(2.0, 5.0)
        
        if self.wander_target:
            reached = self.move_towards(self.wander_target[0], self.wander_target[1], dt)
            if reached:
                self.wander_target = None
    
    def _hunt_behavior(self, dt: float) -> None:
        """Move towards target."""
        if self.target:
            self.move_towards(self.target[0], self.target[1], dt)
    
    def _flee_behavior(self, dt: float) -> None:
        """Move away from danger."""
        if self.target:
            # Move in opposite direction
            dx = self.x - self.target[0]
            dy = self.y - self.target[1]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0:
                flee_x = self.x + (dx / dist) * 5
                flee_y = self.y + (dy / dist) * 5
                self.move_towards(flee_x, flee_y, dt)
    
    def _pick_wander_target(self) -> None:
        """Pick a random nearby position to wander to."""
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(3, 10)
        self.wander_target = (
            self.x + math.cos(angle) * distance,
            self.y + math.sin(angle) * distance
        )
    
    def move_towards(self, target_x: float, target_y: float, dt: float) -> bool:
        """
        Move towards a target position.
        
        Args:
            target_x: Target X coordinate
            target_y: Target Y coordinate
            dt: Delta time in seconds
            
        Returns:
            True if reached target, False otherwise
        """
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance < 0.1:
            return True
        
        move_distance = self.speed * dt
        if move_distance >= distance:
            self.x = target_x
            self.y = target_y
            return True
        else:
            self.x += (dx / distance) * move_distance
            self.y += (dy / distance) * move_distance
            return False
    
    def can_attack(self) -> bool:
        """Check if enemy can attack."""
        return self.attack_cooldown <= 0 and self.is_alive
    
    def attack(self, target) -> int:
        """
        Attack a target.
        
        Args:
            target: Target to attack (ant or other entity)
            
        Returns:
            Damage dealt
        """
        if not self.can_attack():
            return 0
        
        self.attack_cooldown = self.attack_delay
        self.state = EnemyState.ATTACKING
        
        if hasattr(target, 'take_damage'):
            target.take_damage(self.damage)
        
        return self.damage
    
    def take_damage(self, amount: int) -> None:
        """
        Take damage from an attack.
        
        Args:
            amount: Amount of damage to take
        """
        self.health -= amount
        if self.health <= 0:
            self.die()
    
    def die(self) -> None:
        """Handle enemy death."""
        self.is_alive = False
        self.state = EnemyState.DEAD
    
    def set_target(self, x: float, y: float) -> None:
        """Set hunting target."""
        self.target = (x, y)
        self.state = EnemyState.HUNTING
    
    def flee_from(self, x: float, y: float) -> None:
        """Start fleeing from a position."""
        self.target = (x, y)
        self.state = EnemyState.FLEEING
    
    @property
    def position(self) -> Tuple[float, float]:
        """Get current position as tuple."""
        return (self.x, self.y)
    
    @property
    def tile_position(self) -> Tuple[int, int]:
        """Get current tile position."""
        return (int(self.x), int(self.y))
    
    @classmethod
    def create_grasshopper(cls, x: float, y: float) -> 'Enemy':
        """Create a grasshopper enemy."""
        config = get_config().enemy
        return cls(
            enemy_type=EnemyType.GRASSHOPPER,
            x=x, y=y,
            health=config.grasshopper_health,
            max_health=config.grasshopper_health,
            speed=config.grasshopper_speed,
            damage=config.grasshopper_damage,
            attack_range=config.grasshopper_range
        )
    
    @classmethod
    def create_centipede(cls, x: float, y: float) -> 'Enemy':
        """Create a centipede enemy."""
        config = get_config().enemy
        return cls(
            enemy_type=EnemyType.CENTIPEDE,
            x=x, y=y,
            health=config.centipede_health,
            max_health=config.centipede_health,
            speed=config.centipede_speed,
            damage=config.centipede_damage,
            attack_range=config.centipede_range
        )
    
    @classmethod
    def create_spider(cls, x: float, y: float) -> 'Enemy':
        """Create a spider enemy."""
        config = get_config().enemy
        return cls(
            enemy_type=EnemyType.SPIDER,
            x=x, y=y,
            health=config.spider_health,
            max_health=config.spider_health,
            speed=config.spider_speed,
            damage=config.spider_damage,
            attack_range=config.spider_range
        )


@dataclass
class EnemyManager:
    """
    Manages all enemies in the game.
    
    Handles:
    - Enemy spawning
    - Enemy updates
    - Enemy removal
    
    Attributes:
        enemies: List of all active enemies
        spawn_cooldown: Time until next spawn check
    """
    
    enemies: List[Enemy] = field(default_factory=list)
    spawn_cooldown: float = 5.0
    max_enemies: int = 20
    
    def update(self, dt: float, day_night_cycle, 
               colony_position: Tuple[float, float]) -> None:
        """
        Update all enemies and handle spawning.
        
        Args:
            dt: Delta time in seconds
            day_night_cycle: Day/night cycle for spawn rates
            colony_position: Position of colony entrance
        """
        # Update existing enemies
        dead_enemies = []
        for enemy in self.enemies:
            enemy.update(dt)
            if not enemy.is_alive:
                dead_enemies.append(enemy)
        
        # Remove dead enemies
        for enemy in dead_enemies:
            self.enemies.remove(enemy)
        
        # Spawn new enemies
        self.spawn_cooldown -= dt
        if self.spawn_cooldown <= 0 and len(self.enemies) < self.max_enemies:
            self._try_spawn_enemy(day_night_cycle, colony_position)
            self.spawn_cooldown = random.uniform(3.0, 10.0)
    
    def _try_spawn_enemy(self, day_night_cycle, 
                         colony_position: Tuple[float, float]) -> None:
        """Try to spawn a new enemy."""
        spawn_chance = day_night_cycle.enemy_spawn_chance
        
        if random.random() < spawn_chance:
            # Spawn at random distance from colony
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(30, 50)
            spawn_x = colony_position[0] + math.cos(angle) * distance
            spawn_y = colony_position[1] + math.sin(angle) * distance
            
            # Random enemy type
            enemy_type = random.choice([EnemyType.GRASSHOPPER, 
                                       EnemyType.CENTIPEDE, 
                                       EnemyType.SPIDER])
            
            if enemy_type == EnemyType.GRASSHOPPER:
                enemy = Enemy.create_grasshopper(spawn_x, spawn_y)
            elif enemy_type == EnemyType.CENTIPEDE:
                enemy = Enemy.create_centipede(spawn_x, spawn_y)
            else:
                enemy = Enemy.create_spider(spawn_x, spawn_y)
            
            self.enemies.append(enemy)
    
    def get_enemies_in_radius(self, x: float, y: float, 
                              radius: float) -> List[Enemy]:
        """
        Get all enemies within a radius.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            radius: Search radius
            
        Returns:
            List of enemies in radius
        """
        result = []
        for enemy in self.enemies:
            dx = enemy.x - x
            dy = enemy.y - y
            if dx * dx + dy * dy <= radius * radius:
                result.append(enemy)
        return result
    
    def get_nearest_enemy(self, x: float, y: float, 
                          max_radius: float = 20.0) -> Optional[Enemy]:
        """
        Get the nearest enemy to a position.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            max_radius: Maximum search radius
            
        Returns:
            Nearest enemy or None
        """
        enemies = self.get_enemies_in_radius(x, y, max_radius)
        if not enemies:
            return None
        
        return min(enemies, key=lambda e: 
                   (e.x - x) ** 2 + (e.y - y) ** 2)
    
    def add_enemy(self, enemy: Enemy) -> None:
        """Add an enemy to the manager."""
        self.enemies.append(enemy)
    
    def remove_enemy(self, enemy: Enemy) -> None:
        """Remove an enemy from the manager."""
        if enemy in self.enemies:
            self.enemies.remove(enemy)
    
    @property
    def enemy_count(self) -> int:
        """Get number of active enemies."""
        return len(self.enemies)
