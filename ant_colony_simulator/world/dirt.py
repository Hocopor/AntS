"""
Dirt Module - Digging system and dirt transportation
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List
from enum import Enum, auto


class DirtLocation(Enum):
    """Where dirt is currently located."""
    GROUND = auto()  # On the surface
    CARRIED = auto()  # Being carried by an ant
    PILE = auto()  # Dropped on ground


@dataclass
class Dirt:
    """
    Represents a unit of dirt that can be carried and placed.
    
    When ants dig tunnels, they extract dirt and carry it to the surface.
    
    Attributes:
        x: X position in world coordinates
        y: Y position in world coordinates
        level: Current vertical level (0 = surface)
        amount: Amount of dirt (1 = one tile worth)
        location: Where this dirt currently is
        carrier_id: ID of ant carrying this dirt (if any)
    """
    
    x: float = 0.0
    y: float = 0.0
    level: int = 1
    amount: int = 1
    location: DirtLocation = DirtLocation.GROUND
    carrier_id: Optional[int] = None
    
    def pick_up(self, carrier_id: int) -> bool:
        """
        Pick up this dirt.
        
        Args:
            carrier_id: ID of the ant picking up
            
        Returns:
            True if successful
        """
        if self.location == DirtLocation.GROUND:
            self.location = DirtLocation.CARRIED
            self.carrier_id = carrier_id
            return True
        return False
    
    def drop(self, x: float, y: float, level: int = 0) -> None:
        """
        Drop this dirt at a position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level to drop at
        """
        self.x = x
        self.y = y
        self.level = level
        self.location = DirtLocation.PILE
        self.carrier_id = None
    
    def place_on_surface(self, x: float, y: float) -> Tuple[int, int]:
        """
        Place dirt on surface, creating a mound.
        
        Args:
            x: X coordinate
            y: Y coordinate
            
        Returns:
            Position where dirt was placed
        """
        self.x = x
        self.y = y
        self.level = 0
        self.location = DirtLocation.GROUND
        return (int(x), int(y))


@dataclass
class DirtManager:
    """
    Manages all dirt piles in the game.
    
    Handles:
    - Dirt creation when digging
    - Dirt tracking
    - Surface mound building
    
    Attributes:
        dirt_piles: List of all dirt piles
    """
    
    dirt_piles: List[Dirt] = field(default_factory=list)
    
    def create_dirt_from_dig(self, x: float, y: float, 
                             level: int, amount: int = 1) -> Dirt:
        """
        Create dirt from digging action.
        
        Args:
            x: X coordinate where digging occurred
            y: Y coordinate where digging occurred
            level: Level where digging occurred
            amount: Amount of dirt created
            
        Returns:
            The created dirt
        """
        dirt = Dirt(x=x, y=y, level=level, amount=amount)
        self.dirt_piles.append(dirt)
        return dirt
    
    def get_dirt_at(self, x: int, y: int, level: int) -> Optional[Dirt]:
        """
        Get dirt at a specific position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
            
        Returns:
            Dirt at position or None
        """
        for dirt in self.dirt_piles:
            if (int(dirt.x) == x and int(dirt.y) == y and 
                dirt.level == level and dirt.location != DirtLocation.CARRIED):
                return dirt
        return None
    
    def get_carried_dirt(self, carrier_id: int) -> Optional[Dirt]:
        """
        Get dirt being carried by a specific ant.
        
        Args:
            carrier_id: ID of the carrier ant
            
        Returns:
            Dirt being carried or None
        """
        for dirt in self.dirt_piles:
            if dirt.carrier_id == carrier_id and dirt.location == DirtLocation.CARRIED:
                return dirt
        return None
    
    def remove_dirt(self, dirt: Dirt) -> None:
        """Remove dirt from the manager."""
        if dirt in self.dirt_piles:
            self.dirt_piles.remove(dirt)
    
    def get_surface_piles(self) -> List[Dirt]:
        """Get all dirt piles on the surface."""
        return [d for d in self.dirt_piles 
                if d.level == 0 and d.location == DirtLocation.GROUND]
    
    @property
    def total_dirt(self) -> int:
        """Get total amount of dirt."""
        return sum(d.amount for d in self.dirt_piles)
