"""
Queen Ant Module - Queen ant specialization
"""

from dataclasses import dataclass, field
from typing import List, Optional
from ants.ant import Ant, AntType, AntState
from ants.nurse_ant import Egg


@dataclass
class QueenAnt(Ant):
    """
    Queen ant - the mother of the colony.
    
    The queen:
    - Lays eggs to grow the colony
    - Requires food and water from workers
    - Cannot move much
    - Is protected by soldiers
    
    Attributes:
        egg_lay_rate: Eggs per game tick when fed
        eggs_laid: Total eggs laid
        max_eggs_at_once: Maximum eggs that can be ready
        ready_eggs: Eggs ready to be moved to nursery
        chamber_position: Position of queen's chamber
    """
    
    ant_type: AntType = AntType.QUEEN
    health: int = 200
    max_health: int = 200
    speed: float = 0.5  # Very slow
    hunger: float = 30.0
    thirst: float = 30.0
    egg_lay_rate: float = 0.01  # Chance per tick
    eggs_laid: int = 0
    max_eggs_at_once: int = 10
    ready_eggs: List[Egg] = field(default_factory=list)
    chamber_position: Optional[tuple] = None
    
    def update(self, dt: float) -> None:
        """Update queen state."""
        super().update(dt)
        
        # Try to lay egg if healthy and fed
        if self.can_lay_egg():
            self.try_lay_egg()
            
    def can_lay_egg(self) -> bool:
        """Check if queen can lay an egg."""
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
        import random
        
        if random.random() < self.egg_lay_rate:
            egg = Egg(
                x=self.x,
                y=self.y,
                hatch_time=2000  # Ticks to hatch
            )
            self.ready_eggs.append(egg)
            self.eggs_laid += 1
            self.state = AntState.LAYING
            
            # Laying costs energy and increases hunger
            self.energy -= 10
            self.hunger += 5
            self.thirst += 3
            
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
        
    @property
    def colony_size_contribution(self) -> int:
        """Get the number of eggs that could become ants."""
        return self.eggs_laid
