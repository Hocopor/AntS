"""
Room Manager Module - Manages all rooms in the colony
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field

from rooms.room import Room, RoomType


@dataclass
class RoomManager:
    """
    Manages all rooms in the colony.
    
    Handles:
    - Room creation and removal
    - Finding rooms by type
    - Resource distribution
    - Automatic room creation when needed
    
    Attributes:
        rooms: List of all rooms
        rooms_by_type: Dictionary mapping RoomType to room lists
        entrance_position: Colony entrance coordinates
    """
    
    rooms: List[Room] = field(default_factory=list)
    rooms_by_type: Dict[RoomType, List[Room]] = field(default_factory=dict)
    entrance_position: Tuple[int, int] = (0, 0)
    
    def add_room(self, room: Room) -> None:
        """
        Add a room to the colony.
        
        Args:
            room: Room to add
        """
        self.rooms.append(room)
        
        if room.room_type not in self.rooms_by_type:
            self.rooms_by_type[room.room_type] = []
        self.rooms_by_type[room.room_type].append(room)
        
    def remove_room(self, room: Room) -> None:
        """
        Remove a room from the colony.
        
        Args:
            room: Room to remove
        """
        if room in self.rooms:
            self.rooms.remove(room)
            
        if room.room_type in self.rooms_by_type:
            if room in self.rooms_by_type[room.room_type]:
                self.rooms_by_type[room.room_type].remove(room)
                
    def get_rooms_by_type(self, room_type: RoomType) -> List[Room]:
        """
        Get all rooms of a specific type.
        
        Args:
            room_type: Type of room
            
        Returns:
            List of rooms
        """
        return self.rooms_by_type.get(room_type, [])
    
    def get_room_at(self, x: int, y: int, level: int = 1) -> Optional[Room]:
        """
        Get room at a specific position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
            
        Returns:
            Room at position or None
        """
        for room in self.rooms:
            if room.level == level and room.contains(x, y):
                return room
        return None
    
    def get_nearest_room(self, x: int, y: int, 
                         room_type: Optional[RoomType] = None,
                         level: int = 1) -> Optional[Room]:
        """
        Get the nearest room of a type.
        
        Args:
            x: X coordinate
            y: Y coordinate
            room_type: Optional type filter
            level: Level number
            
        Returns:
            Nearest room or None
        """
        rooms = self.rooms if room_type is None else self.get_rooms_by_type(room_type)
        rooms = [r for r in rooms if r.level == level]
        
        if not rooms:
            return None
            
        return min(rooms, key=lambda r: r.distance_from(x, y))
    
    def get_warehouse_with_space(self, level: int = 1) -> Optional[Room]:
        """
        Get a warehouse with available storage space.
        
        Args:
            level: Level number
            
        Returns:
            Warehouse with space or None
        """
        warehouses = self.get_rooms_by_type(RoomType.WAREHOUSE)
        warehouses = [w for w in warehouses if w.level == level and not w.is_full]
        
        if not warehouses:
            return None
            
        # Return the one with most space
        return max(warehouses, key=lambda w: w.available_space)
    
    def get_warehouse_with_resource(self, resource_type: str,
                                    level: int = 1) -> Optional[Room]:
        """
        Get a warehouse that has a specific resource.
        
        Args:
            resource_type: Type of resource
            level: Level number
            
        Returns:
            Warehouse with resource or None
        """
        warehouses = self.get_rooms_by_type(RoomType.WAREHOUSE)
        warehouses = [w for w in warehouses 
                     if w.level == level and w.get_resource(resource_type) > 0]
        
        if not warehouses:
            return None
            
        # Return the one with most of that resource
        return max(warehouses, key=lambda w: w.get_resource(resource_type))
    
    def get_queen_chamber(self, level: int = 1) -> Optional[Room]:
        """
        Get the queen's chamber.
        
        Args:
            level: Level number
            
        Returns:
            Queen chamber or None
        """
        chambers = self.get_rooms_by_type(RoomType.QUEEN_CHAMBER)
        for chamber in chambers:
            if chamber.level == level:
                return chamber
        return None
    
    def get_nursery(self, level: int = 1) -> Optional[Room]:
        """
        Get a nursery room.
        
        Args:
            level: Level number
            
        Returns:
            Nursery or None
        """
        nurseries = self.get_rooms_by_type(RoomType.NURSERY)
        for nursery in nurseries:
            if nursery.level == level:
                return nursery
        return None
    
    def check_need_new_room(self, room_type: RoomType) -> bool:
        """
        Check if a new room of a type is needed.
        
        Args:
            room_type: Type of room to check
            
        Returns:
            True if new room needed
        """
        if room_type == RoomType.WAREHOUSE:
            # Need new warehouse if all are full
            warehouses = self.get_rooms_by_type(RoomType.WAREHOUSE)
            return all(w.is_full for w in warehouses) if warehouses else True
            
        elif room_type == RoomType.NURSERY:
            # Need nursery if none exists
            return len(self.get_rooms_by_type(RoomType.NURSERY)) == 0
            
        elif room_type == RoomType.QUEEN_CHAMBER:
            # Need queen chamber if none exists
            return len(self.get_rooms_by_type(RoomType.QUEEN_CHAMBER)) == 0
            
        elif room_type == RoomType.BARRACKS:
            # Need barracks based on soldier count
            return len(self.get_rooms_by_type(RoomType.BARRACKS)) == 0
            
        return False
    
    def get_total_storage(self, resource_type: str) -> int:
        """
        Get total amount of a resource in all warehouses.
        
        Args:
            resource_type: Type of resource
            
        Returns:
            Total amount stored
        """
        total = 0
        for warehouse in self.get_rooms_by_type(RoomType.WAREHOUSE):
            total += warehouse.get_resource(resource_type)
        return total
    
    def initialize_colony(self, entrance_x: int, entrance_y: int) -> None:
        """
        Initialize rooms for a new colony.
        
        Args:
            entrance_x: Entrance X coordinate
            entrance_y: Entrance Y coordinate
        """
        self.entrance_position = (entrance_x, entrance_y)
        
        # Create initial queen chamber
        queen_chamber = Room.create_queen_chamber(
            entrance_x - 4, entrance_y - 8,
            level=1
        )
        self.add_room(queen_chamber)
        
        # Create initial warehouse with starting resources
        warehouse = Room.create_warehouse(
            entrance_x + 2, entrance_y - 6,
            level=1
        )
        # Add starting resources so ants don't starve immediately
        warehouse.add_resource('food', 100)
        warehouse.add_resource('water', 100)
        self.add_room(warehouse)
        
        # Create initial nursery
        nursery = Room.create_nursery(
            entrance_x - 8, entrance_y - 6,
            level=1
        )
        self.add_room(nursery)
        
    @property
    def room_count(self) -> int:
        """Get total number of rooms."""
        return len(self.rooms)
