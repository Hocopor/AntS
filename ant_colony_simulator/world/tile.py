"""
Tile Module - Tile types and tile data
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional


class TileType(Enum):
    """Enumeration of all tile types in the game."""
    
    # Underground tiles
    DIRT = auto()       # Solid dirt that can be dug
    EMPTY = auto()      # Empty space (air)
    TUNNEL = auto()     # Dug tunnel
    ROOM = auto()       # Room space
    
    # Surface tiles
    GRASS = auto()      # Surface grass
    STONE = auto()      # Stone obstacle
    WATER = auto()      # Water source
    FOOD = auto()       # Food source on surface
    
    # Special tiles
    ENTRANCE = auto()   # Colony entrance (vertical tunnel to surface)
    VERTICAL_TUNNEL = auto()  # Vertical shaft between levels
    QUEEN_CHAMBER = auto()  # Special room for queen
    
    # Obstacles
    ROOT = auto()       # Tree root (diggable but harder)
    ROCK = auto()       # Small rock (obstacle)


@dataclass
class Tile:
    """
    Represents a single tile in the world.
    
    Attributes:
        type: The type of this tile
        hardness: How difficult to dig (0 = already empty, higher = harder)
        resource_amount: Amount of resource if this is a resource tile
        level: Which vertical level this tile is on (0 = surface)
    """
    
    type: TileType
    hardness: int = 0
    resource_amount: int = 0
    level: int = 0
    
    @property
    def is_solid(self) -> bool:
        """Check if this tile blocks movement."""
        return self.type in (TileType.DIRT, TileType.STONE, TileType.ROCK)
    
    @property
    def is_diggable(self) -> bool:
        """Check if this tile can be dug by ants."""
        return self.type in (TileType.DIRT, TileType.ROOT)
    
    @property
    def is_walkable(self) -> bool:
        """Check if ants can walk on this tile."""
        return self.type in (
            TileType.EMPTY, TileType.TUNNEL, TileType.ROOM,
            TileType.GRASS, TileType.ENTRANCE, TileType.QUEEN_CHAMBER,
            TileType.VERTICAL_TUNNEL
        )
    
    @property
    def is_vertical_passage(self) -> bool:
        """Check if this tile allows vertical movement between levels."""
        return self.type in (TileType.ENTRANCE, TileType.VERTICAL_TUNNEL)
    
    @property
    def has_resource(self) -> bool:
        """Check if this tile contains a resource."""
        return self.type in (TileType.FOOD, TileType.WATER) and self.resource_amount > 0
    
    def dig(self, amount: int = 1) -> bool:
        """
        Attempt to dig this tile.
        
        Args:
            amount: How much hardness to remove
            
        Returns:
            True if tile was dug through, False otherwise
        """
        if not self.is_diggable:
            return False
            
        self.hardness -= amount
        if self.hardness <= 0:
            self.type = TileType.TUNNEL
            self.hardness = 0
            return True
        return False
    
    def harvest(self, amount: int = 1) -> int:
        """
        Harvest resources from this tile.
        
        Args:
            amount: How much to harvest
            
        Returns:
            Actual amount harvested
        """
        if not self.has_resource:
            return 0
            
        harvested = min(amount, self.resource_amount)
        self.resource_amount -= harvested
        
        if self.resource_amount <= 0:
            self.type = TileType.GRASS if self.level == 0 else TileType.EMPTY
            
        return harvested
    
    @classmethod
    def create_dirt(cls, level: int = 1) -> 'Tile':
        """Create a dirt tile with default hardness."""
        return cls(type=TileType.DIRT, hardness=3, level=level)
    
    @classmethod
    def create_grass(cls) -> 'Tile':
        """Create a surface grass tile."""
        return cls(type=TileType.GRASS, level=0)
    
    @classmethod
    def create_food(cls, amount: int = 50) -> 'Tile':
        """Create a food source tile."""
        return cls(type=TileType.FOOD, resource_amount=amount, level=0)
    
    @classmethod
    def create_water(cls, amount: int = 100) -> 'Tile':
        """Create a water source tile."""
        return cls(type=TileType.WATER, resource_amount=amount, level=0)
