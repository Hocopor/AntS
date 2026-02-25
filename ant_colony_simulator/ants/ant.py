"""
Ant Module - Base ant class and common functionality
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, Tuple, List
import math


class AntType(Enum):
    """Types of ants in the colony."""
    WORKER = auto()
    SOLDIER = auto()
    NURSE = auto()
    QUEEN = auto()


class AntState(Enum):
    """Possible states for an ant."""
    IDLE = auto()
    MOVING = auto()
    DIGGING = auto()
    CARRYING = auto()
    EATING = auto()
    DRINKING = auto()
    ATTACKING = auto()
    FLEEING = auto()
    CARING = auto()  # For nurses caring for eggs/larvae
    LAYING = auto()  # For queen laying eggs


@dataclass
class Ant:
    """
    Base class for all ant types.
    
    Attributes:
        ant_type: Type of this ant
        x: X position in world coordinates
        y: Y position in world coordinates
        level: Current vertical level
        health: Current health points
        max_health: Maximum health points
        hunger: Hunger level (0 = full, 100 = starving)
        thirst: Thirst level (0 = hydrated, 100 = dehydrated)
        energy: Energy for actions
        max_energy: Maximum energy
        age: Age in game ticks
        state: Current behavioral state
        target: Current target position or entity
        carrying: What the ant is carrying (resource type)
        carrying_amount: Amount of carried resource
        speed: Movement speed in tiles per second
        attack_power: Damage dealt when attacking
        is_alive: Whether this ant is alive
    """
    
    ant_type: AntType = AntType.WORKER
    x: float = 0.0
    y: float = 0.0
    level: int = 1  # Start underground
    health: int = 100
    max_health: int = 100
    hunger: float = 0.0
    thirst: float = 0.0
    energy: float = 100.0
    max_energy: float = 100.0
    age: int = 0
    state: AntState = AntState.IDLE
    target: Optional[Tuple[float, float]] = None
    carrying: Optional[str] = None
    carrying_amount: int = 0
    speed: float = 2.0
    attack_power: int = 10
    is_alive: bool = True
    selected: bool = False  # For UI selection
    
    # Colony entrance position for navigation
    _entrance_position: Tuple[int, int] = field(default=(0, 0))
    
    # Unique ID for tracking - use a counter to ensure uniqueness
    _id: int = field(default_factory=lambda: id(object()))
    
    # Class-level counter for unique IDs
    _next_id: int = 1
    
    def __post_init__(self):
        """Assign unique ID after initialization."""
        if not hasattr(self, '_id_assigned'):
            self._id = Ant._next_id
            Ant._next_id += 1
            self._id_assigned = True
    
    def update(self, dt: float) -> None:
        """
        Update ant state each frame.
        
        Args:
            dt: Delta time in seconds
        """
        if not self.is_alive:
            return
            
        # Age the ant
        self.age += 1
        
        # Increase hunger and thirst over time
        self.hunger = min(100, self.hunger + 0.1 * dt)
        self.thirst = min(100, self.thirst + 0.15 * dt)
        
        # Take damage if starving or dehydrated
        if self.hunger >= 100:
            self.health -= 1
        if self.thirst >= 100:
            self.health -= 2
            
        # Check death
        if self.health <= 0:
            self.die()
            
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
        
        if distance < 0.1:  # Close enough
            return True
            
        # Normalize and apply speed
        move_distance = self.speed * dt
        if move_distance >= distance:
            self.x = target_x
            self.y = target_y
            return True
        else:
            self.x += (dx / distance) * move_distance
            self.y += (dy / distance) * move_distance
            return False
            
    def set_target(self, x: float, y: float) -> None:
        """Set movement target."""
        self.target = (x, y)
        self.state = AntState.MOVING
        
    def clear_target(self) -> None:
        """Clear current target."""
        self.target = None
        
    def take_damage(self, amount: int) -> None:
        """
        Take damage from an attack.
        
        Args:
            amount: Amount of damage to take
        """
        self.health -= amount
        if self.health <= 0:
            self.die()
            
    def heal(self, amount: int) -> None:
        """
        Heal damage.
        
        Args:
            amount: Amount to heal
        """
        self.health = min(self.max_health, self.health + amount)
        
    def eat(self, amount: float) -> float:
        """
        Consume food to reduce hunger.
        
        Args:
            amount: Amount of food to eat
            
        Returns:
            Actual amount consumed
        """
        consumed = min(amount, self.hunger)
        self.hunger -= consumed
        return consumed
        
    def drink(self, amount: float) -> float:
        """
        Consume water to reduce thirst.
        
        Args:
            amount: Amount of water to drink
            
        Returns:
            Actual amount consumed
        """
        consumed = min(amount, self.thirst)
        self.thirst -= consumed
        return consumed
        
    def pick_up(self, resource_type: str, amount: int) -> bool:
        """
        Pick up a resource.
        
        Args:
            resource_type: Type of resource
            amount: Amount to pick up
            
        Returns:
            True if successful
        """
        if self.carrying is None or self.carrying == resource_type:
            self.carrying = resource_type
            self.carrying_amount += amount
            self.state = AntState.CARRYING
            return True
        return False
        
    def drop(self) -> Tuple[Optional[str], int]:
        """
        Drop carried resource.
        
        Returns:
            Tuple of (resource_type, amount)
        """
        result = (self.carrying, self.carrying_amount)
        self.carrying = None
        self.carrying_amount = 0
        self.state = AntState.IDLE
        return result
        
    def die(self) -> None:
        """Handle ant death."""
        self.is_alive = False
        self.state = AntState.IDLE
        
    @property
    def position(self) -> Tuple[float, float]:
        """Get current position as tuple."""
        return (self.x, self.y)
    
    @property
    def tile_position(self) -> Tuple[int, int]:
        """Get current tile position."""
        return (int(self.x), int(self.y))
    
    @property
    def is_hungry(self) -> bool:
        """Check if ant needs food."""
        return self.hunger > 50
    
    @property
    def is_thirsty(self) -> bool:
        """Check if ant needs water."""
        return self.thirst > 50
    
    @property
    def is_carrying(self) -> bool:
        """Check if ant is carrying something."""
        return self.carrying_amount > 0
    
    @property
    def needs(self) -> dict:
        """Get current needs status."""
        return {
            'hunger': self.hunger,
            'thirst': self.thirst,
            'health': self.health / self.max_health,
            'energy': self.energy / self.max_energy
        }
