"""
Nurse Ant Module - Nurse ant specialization

Implements nurse ant behavior according to technical specification:
- Care for eggs and larvae
- Pick up eggs from queen
- Carry eggs to nursery
- Feed larvae with food from warehouse
- Coordinate via interaction pheromone
"""

from dataclasses import dataclass, field
from typing import Optional, List
from ants.ant import Ant, AntType, AntState
import random


@dataclass
class Egg:
    """
    Represents an egg or larva in the colony.
    
    Lifecycle:
    1. Egg stage: laid by queen, needs to be moved to nursery
    2. Larva stage: needs food from nurses
    3. Hatch: becomes a new ant
    
    Attributes:
        x: X position
        y: Y position
        age: Ticks since laid
        hatch_time: Ticks needed to hatch
        needs_food: Food needed by larva
        is_larva: Whether this is a larva (vs egg)
        cared_by: ID of nurse caring for this egg
    """
    x: float
    y: float
    age: int = 0  # Ticks since laid
    hatch_time: int = 1000  # Ticks needed to hatch
    needs_food: float = 0.0
    is_larva: bool = False
    cared_by: Optional[int] = None
    
    # Stage thresholds
    larva_age: int = 300  # Age at which egg becomes larva
    
    def update(self, dt: float) -> None:
        """Update egg/larva state."""
        self.age += 1
        
        # Transform to larva at certain age
        if not self.is_larva and self.age >= self.larva_age:
            self.is_larva = True
            
        # Larvae need food over time
        if self.is_larva:
            self.needs_food += 0.1 * dt
            
    def hatch(self) -> bool:
        """Check if ready to hatch."""
        return self.age >= self.hatch_time and self.needs_food < 5
    
    def feed(self, amount: float) -> float:
        """
        Feed the larva.
        
        Args:
            amount: Amount of food to give
            
        Returns:
            Amount actually consumed
        """
        fed = min(amount, self.needs_food)
        self.needs_food -= fed
        return fed
    
    def get_stage_name(self) -> str:
        """Get current stage name."""
        if self.age < self.larva_age:
            return "Яйцо"
        elif self.age < self.hatch_time:
            return "Личинка"
        else:
            return "Куколка"
    
    def get_progress(self) -> float:
        """Get hatching progress (0.0 to 1.0)."""
        return min(1.0, self.age / self.hatch_time)
    
    def needs_care(self) -> bool:
        """Check if egg/larva needs attention."""
        return self.needs_food > 10 or not self.is_larva


@dataclass
class NurseAnt(Ant):
    """
    Nurse ant - cares for eggs and larvae.
    
    Nurses are responsible for raising the next generation:
    - Pick up eggs from queen's chamber
    - Carry eggs to nursery
    - Feed hungry larvae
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
    cared_for: List[Egg] = field(default_factory=list)
    max_care_count: int = 5
    
    # Statistics
    eggs_moved: int = 0
    larvae_fed: int = 0
    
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
            egg.cared_by = self._id
            
    def stop_caring(self, egg: Egg) -> None:
        """
        Remove an egg from care list.
        
        Args:
            egg: Egg to stop caring for
        """
        if egg in self.cared_for:
            self.cared_for.remove(egg)
            egg.cared_by = None
            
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
            fed = larva.feed(food_amount)
            if fed > 0:
                self.larvae_fed += 1
            return fed
        return 0
    
    def get_hungry_larvae(self) -> List[Egg]:
        """Get list of larvae that need food."""
        return [egg for egg in self.cared_for 
                if egg.is_larva and egg.needs_food > 5]
    
    def get_eggs_count(self) -> int:
        """Get count of eggs (not larvae)."""
        return sum(1 for egg in self.cared_for if not egg.is_larva)
    
    def get_larvae_count(self) -> int:
        """Get count of larvae."""
        return sum(1 for egg in self.cared_for if egg.is_larva)
    
    def has_capacity(self) -> bool:
        """Check if nurse can take more eggs."""
        return len(self.cared_for) < self.max_care_count
        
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
            # Note: actual ant spawning handled by AntManager
    
    def get_status_description(self) -> str:
        """Get detailed status description for UI."""
        status_parts = []
        
        # State
        state_names = {
            AntState.IDLE: "Ожидает",
            AntState.MOVING: "Движется",
            AntState.CARRYING: "Несёт яйцо",
            AntState.CARING: "Ухаживает",
            AntState.EATING: "Ест",
            AntState.DRINKING: "Пьёт",
        }
        status_parts.append(state_names.get(self.state, "Неизвестно"))
        
        # Carrying
        if self.carrying_egg:
            status_parts.append("несёт яйцо")
        
        # Caring stats
        if self.cared_for:
            eggs = self.get_eggs_count()
            larvae = self.get_larvae_count()
            if eggs > 0:
                status_parts.append(f"яиц: {eggs}")
            if larvae > 0:
                status_parts.append(f"личинок: {larvae}")
        
        # Needs
        if self.hunger > 70:
            status_parts.append("ГОЛОДНА")
        if self.thirst > 70:
            status_parts.append("ХОЧЕТ ПИТЬ")
        
        return " | ".join(status_parts)
    
    def get_workload(self) -> float:
        """Get current workload (0.0 to 1.0)."""
        return len(self.cared_for) / self.max_care_count
