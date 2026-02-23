"""
Queen Ant Module - Queen ant specialization

Implements queen ant behavior according to technical specification:
- Stays in her chamber (minimal movement)
- Lays eggs periodically (requires food and water)
- Emits interaction pheromone when needs food/water
- Does NOT move around like other ants
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from ants.ant import Ant, AntType, AntState
from ants.nurse_ant import Egg
import random


@dataclass
class QueenAnt(Ant):
    """
    Queen ant - the mother of the colony.
    
    The queen is the most important ant:
    - Lays eggs to grow the colony
    - Requires food and water from workers
    - Cannot move much (stays in chamber)
    - Is protected by soldiers
    - Signals needs via interaction pheromone
    
    Attributes:
        egg_lay_rate: Eggs per game tick when fed
        eggs_laid: Total eggs laid
        max_eggs_at_once: Maximum eggs that can be ready
        ready_eggs: Eggs ready to be moved to nursery
        chamber_position: Position of queen's chamber
        food_threshold: Hunger level at which queen signals for food
        water_threshold: Thirst level at which queen signals for water
    """
    
    ant_type: AntType = AntType.QUEEN
    health: int = 200
    max_health: int = 200
    speed: float = 0.1  # Very slow - queen barely moves
    hunger: float = 30.0
    thirst: float = 30.0
    egg_lay_rate: float = 0.01  # Chance per tick
    eggs_laid: int = 0
    max_eggs_at_once: int = 10
    ready_eggs: List[Egg] = field(default_factory=list)
    chamber_position: Optional[Tuple[float, float]] = None
    
    # Thresholds for signaling needs
    food_threshold: float = 50.0
    water_threshold: float = 50.0
    
    # Egg laying costs
    hunger_per_egg: float = 5.0
    thirst_per_egg: float = 3.0
    energy_per_egg: float = 10.0
    
    # Movement limits
    movement_radius: float = 2.0  # Max distance from chamber center
    
    def update(self, dt: float) -> None:
        """Update queen state."""
        super().update(dt)
        
        # Try to lay egg if healthy and fed
        if self.can_lay_egg():
            self.try_lay_egg()
            
    def can_lay_egg(self) -> bool:
        """
        Check if queen can lay an egg.
        
        Requirements:
        - Health > 50
        - Hunger < 70
        - Thirst < 70
        - Not at max eggs
        """
        return (
            self.health > 50 and
            self.hunger < 70 and
            self.thirst < 70 and
            len(self.ready_eggs) < self.max_eggs_at_once
        )
        
    def try_lay_egg(self) -> Optional[Egg]:
        """
        Attempt to lay an egg.
        
        Returns:
            New egg if laid, None otherwise
        """
        if random.random() < self.egg_lay_rate:
            egg = Egg(
                x=self.x,
                y=self.y,
                hatch_time=2000  # Ticks to hatch
            )
            self.ready_eggs.append(egg)
            self.eggs_laid += 1
            self.state = AntState.LAYING
            
            # Laying costs energy and increases hunger/thirst
            self.energy -= self.energy_per_egg
            self.hunger = min(100, self.hunger + self.hunger_per_egg)
            self.thirst = min(100, self.thirst + self.thirst_per_egg)
            
            return egg
        return None
        
    def give_egg(self) -> Optional[Egg]:
        """
        Give an egg to a nurse.
        
        Returns:
            An egg from the ready eggs list
        """
        if self.ready_eggs:
            return self.ready_eggs.pop(0)
        return None
        
    def receive_food(self, amount: float) -> float:
        """
        Receive food from a worker.
        
        Args:
            amount: Amount of food given
            
        Returns:
            Amount consumed
        """
        return self.eat(amount)
        
    def receive_water(self, amount: float) -> float:
        """
        Receive water from a worker.
        
        Args:
            amount: Amount of water given
            
        Returns:
            Amount consumed
        """
        return self.drink(amount)
        
    def set_chamber(self, x: float, y: float) -> None:
        """
        Set the queen's chamber position.
        
        Args:
            x: Chamber X coordinate
            y: Chamber Y coordinate
        """
        self.chamber_position = (x, y)
        self.x = x
        self.y = y
        
    def move_in_chamber(self) -> None:
        """
        Make small movement within chamber.
        
        Queen moves very little, just slight adjustments.
        """
        if not self.chamber_position:
            return
            
        # Small random movement within chamber
        if random.random() < 0.01:  # Rare movement
            offset_x = random.uniform(-self.movement_radius, self.movement_radius)
            offset_y = random.uniform(-self.movement_radius, self.movement_radius)
            
            new_x = self.chamber_position[0] + offset_x
            new_y = self.chamber_position[1] + offset_y
            
            # Only move if within radius
            dist = ((new_x - self.chamber_position[0])**2 + 
                   (new_y - self.chamber_position[1])**2)**0.5
            if dist <= self.movement_radius:
                self.x = new_x
                self.y = new_y
    
    def needs_food(self) -> bool:
        """Check if queen needs food."""
        return self.hunger > self.food_threshold
    
    def needs_water(self) -> bool:
        """Check if queen needs water."""
        return self.thirst > self.water_threshold
    
    def needs_attention(self) -> bool:
        """Check if queen needs worker attention."""
        return self.needs_food() or self.needs_water()
    
    def get_status_description(self) -> str:
        """Get detailed status description for UI."""
        status_parts = []
        
        # State
        state_names = {
            AntState.IDLE: "Отдыхает",
            AntState.LAYING: "Откладывает яйца",
            AntState.EATING: "Ест",
            AntState.DRINKING: "Пьёт",
        }
        status_parts.append(state_names.get(self.state, "Неизвестно"))
        
        # Egg status
        status_parts.append(f"яиц готово: {len(self.ready_eggs)}")
        status_parts.append(f"всего отложено: {self.eggs_laid}")
        
        # Needs
        if self.needs_food():
            status_parts.append("НУЖНА ЕДА")
        if self.needs_water():
            status_parts.append("НУЖНА ВОДА")
        
        # Health
        health_percent = self.health / self.max_health
        if health_percent < 0.5:
            status_parts.append(f"здоровье: {int(health_percent * 100)}%")
        
        return " | ".join(status_parts)
    
    def get_lay_progress(self) -> float:
        """Get progress towards next egg (0.0 to 1.0)."""
        if not self.can_lay_egg():
            return 0.0
        # Approximate progress based on egg_lay_rate
        return min(1.0, len(self.ready_eggs) / self.max_eggs_at_once)
        
    @property
    def colony_size_contribution(self) -> int:
        """Get the number of eggs that could become ants."""
        return self.eggs_laid
    
    @property
    def is_healthy(self) -> bool:
        """Check if queen is healthy."""
        return self.health > self.max_health * 0.5
