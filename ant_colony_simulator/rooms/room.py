"""
Room Module - Room types and room data
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict


class RoomType(Enum):
    """Types of rooms in the colony."""
    
    WAREHOUSE = auto()      # Storage for food and water
    NURSERY = auto()        # Eggs and larvae care
    QUEEN_CHAMBER = auto()  # Queen's room
    BARRACKS = auto()       # Soldier quarters
    FARMS = auto()          # Caterpillar farming (future)
    TUNNEL = auto()         # Connecting tunnels
    SHAFT = auto()          # Vertical shaft between levels


@dataclass
class Room:
    """
    Represents a room in the colony.
    
    Attributes:
        room_type: Type of this room
        x: Top-left X coordinate
        y: Top-left Y coordinate
        width: Room width in tiles
        height: Room height in tiles
        level: Vertical level
        storage: Resources stored in this room
        capacity: Maximum storage capacity
        occupants: List of ant IDs in this room
        is_complete: Whether room is fully dug
    """
    
    room_type: RoomType
    x: int
    y: int
    width: int
    height: int
    level: int = 1
    storage: Dict[str, int] = field(default_factory=dict)
    capacity: int = 100
    occupants: List[int] = field(default_factory=list)
    is_complete: bool = False
    
    @property
    def bounds(self) -> Tuple[int, int, int, int]:
        """Get room bounds as (x, y, x2, y2)."""
        return (self.x, self.y, self.x + self.width - 1, self.y + self.height - 1)
    
    @property
    def center(self) -> Tuple[int, int]:
        """Get center position of room."""
        return (self.x + self.width // 2, self.y + self.height // 2)
    
    @property
    def area(self) -> int:
        """Get room area in tiles."""
        return self.width * self.height
    
    @property
    def tiles(self) -> List[Tuple[int, int]]:
        """Get all tile positions in this room."""
        tiles = []
        for dy in range(self.height):
            for dx in range(self.width):
                tiles.append((self.x + dx, self.y + dy))
        return tiles
    
    def contains(self, x: int, y: int) -> bool:
        """
        Check if a position is within this room.
        
        Args:
            x: X coordinate
            y: Y coordinate
            
        Returns:
            True if position is in room
        """
        return (self.x <= x < self.x + self.width and
                self.y <= y < self.y + self.height)
    
    def distance_from(self, x: int, y: int) -> float:
        """
        Calculate distance from a point to room center.
        
        Args:
            x: X coordinate
            y: Y coordinate
            
        Returns:
            Distance to room center
        """
        cx, cy = self.center
        return ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
    
    def add_resource(self, resource_type: str, amount: int) -> int:
        """
        Add resources to room storage.
        
        Args:
            resource_type: Type of resource
            amount: Amount to add
            
        Returns:
            Amount actually stored
        """
        current_total = sum(self.storage.values())
        available_space = self.capacity - current_total
        
        if available_space <= 0:
            return 0
            
        to_store = min(amount, available_space)
        
        if resource_type not in self.storage:
            self.storage[resource_type] = 0
        self.storage[resource_type] += to_store
        
        return to_store
    
    def remove_resource(self, resource_type: str, amount: int) -> int:
        """
        Remove resources from room storage.
        
        Args:
            resource_type: Type of resource
            amount: Amount to remove
            
        Returns:
            Amount actually removed
        """
        if resource_type not in self.storage:
            return 0
            
        to_remove = min(amount, self.storage[resource_type])
        self.storage[resource_type] -= to_remove
        
        if self.storage[resource_type] <= 0:
            del self.storage[resource_type]
            
        return to_remove
    
    def get_resource(self, resource_type: str) -> int:
        """
        Get amount of a resource in storage.
        
        Args:
            resource_type: Type of resource
            
        Returns:
            Amount stored
        """
        return self.storage.get(resource_type, 0)
    
    @property
    def total_storage(self) -> int:
        """Get total resources stored."""
        return sum(self.storage.values())
    
    @property
    def available_space(self) -> int:
        """Get available storage space."""
        return self.capacity - self.total_storage
    
    @property
    def is_full(self) -> bool:
        """Check if storage is full."""
        return self.available_space <= 0
    
    def add_occupant(self, ant_id: int) -> None:
        """Add an ant to this room."""
        if ant_id not in self.occupants:
            self.occupants.append(ant_id)
            
    def remove_occupant(self, ant_id: int) -> None:
        """Remove an ant from this room."""
        if ant_id in self.occupants:
            self.occupants.remove(ant_id)
            
    @classmethod
    def create_warehouse(cls, x: int, y: int, 
                        width: int = 8, height: int = 6,
                        level: int = 1) -> 'Room':
        """Create a warehouse room."""
        return cls(
            room_type=RoomType.WAREHOUSE,
            x=x, y=y, width=width, height=height,
            level=level,
            capacity=200
        )
    
    @classmethod
    def create_nursery(cls, x: int, y: int,
                      width: int = 6, height: int = 6,
                      level: int = 1) -> 'Room':
        """Create a nursery room."""
        return cls(
            room_type=RoomType.NURSERY,
            x=x, y=y, width=width, height=height,
            level=level,
            capacity=50
        )
    
    @classmethod
    def create_queen_chamber(cls, x: int, y: int,
                            width: int = 8, height: int = 8,
                            level: int = 1) -> 'Room':
        """Create a queen chamber."""
        return cls(
            room_type=RoomType.QUEEN_CHAMBER,
            x=x, y=y, width=width, height=height,
            level=level,
            capacity=100
        )
    
    @classmethod
    def create_barracks(cls, x: int, y: int,
                       width: int = 6, height: int = 4,
                       level: int = 1) -> 'Room':
        """Create a barracks room."""
        return cls(
            room_type=RoomType.BARRACKS,
            x=x, y=y, width=width, height=height,
            level=level,
            capacity=30
        )
