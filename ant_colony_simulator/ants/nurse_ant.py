"""
Nurse Ant Module - Nurse ant specialization
"""

from dataclasses import dataclass
from typing import Optional, List
from ants.ant import Ant, AntType, AntState


@dataclass
class Egg:
    """Represents an egg or larva in the colony."""
    x: float
    y: float
    age: int = 0  # Ticks since laid
    hatch_time: int = 1000  # Ticks needed to hatch
    needs_food: float = 0.0
    is_larva: bool = False
    
    def update(self, dt: float) -> None:
        """Update egg/larva state."""
        self.age += 1
        if self.is_larva:
            self.needs_food += 0.1 * dt
            
    def hatch(self) -> bool:
        """Check if ready to hatch."""
        return self.age >= self.hatch_time
    
    def feed(self, amount: float) -> float:
        """Feed the larva."""
        fed = min(amount, self.needs_food)
        self.needs_food -= fed
        return fed


@dataclass
class NurseAnt(Ant):
    """
    Nurse ant - cares for eggs and larvae.
    
    Nurses can:
    - Move eggs to nursery rooms
    - Feed larvae
    - Protect young from threats
    
    Attributes:
        carrying_egg: Whether carrying an egg
        cared_for: List of eggs/larvae being cared for
        max_care_count: Maximum number of eggs to care for
    """
    
    ant_type: AntType = AntType.NURSE
    health: int = 60
    max_health: int = 60
    speed: float = 1.8
    carrying_egg: Optional[Egg] = None
    cared_for: List[Egg] = None
    max_care_count: int = 5
    
    def __post_init__(self):
        if self.cared_for is None:
            self.cared_for = []
            
    def pick_up_egg(self, egg: Egg) -> bool:
        """
        Pick up an egg or larva.
        
        Args:
            egg: Egg to pick up
            
        Returns:
            True if successful
        """
        if self.carrying_egg is None:
            self.carrying_egg = egg
            self.state = AntState.CARRYING
            return True
        return False
        
    def drop_egg(self) -> Optional[Egg]:
        """
        Drop the carried egg.
        
        Returns:
            The dropped egg or None
        """
        egg = self.carrying_egg
        self.carrying_egg = None
        self.state = AntState.IDLE
        return egg
        
    def care_for(self, egg: Egg) -> None:
        """
        Add an egg to care list.
        
        Args:
            egg: Egg to care for
        """
        if len(self.cared_for) < self.max_care_count:
            self.cared_for.append(egg)
            
    def stop_caring(self, egg: Egg) -> None:
        """
        Remove an egg from care list.
        
        Args:
            egg: Egg to stop caring for
        """
        if egg in self.cared_for:
            self.cared_for.remove(egg)
            
    def feed_larva(self, larva: Egg, food_amount: float) -> float:
        """
        Feed a larva.
        
        Args:
            larva: Larva to feed
            food_amount: Amount of food available
            
        Returns:
            Amount of food used
        """
        if larva in self.cared_for and larva.is_larva:
            self.state = AntState.CARING
            return larva.feed(food_amount)
        return 0
        
    def update(self, dt: float) -> None:
        """Update nurse and cared-for eggs."""
        super().update(dt)
        
        # Update all cared-for eggs
        for egg in self.cared_for:
            egg.update(dt)
            
        # Check for hatching
        hatched = [egg for egg in self.cared_for if egg.hatch()]
        for egg in hatched:
            self.cared_for.remove(egg)
            # TODO: Create new ant from hatched egg
