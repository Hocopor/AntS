"""
Colony Module - Main colony management class

Coordinates all colony systems according to technical specification:
- Ant population management
- Pheromone networks
- Room management
- Building projects
- Resource storage
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict, Any
import random

from ants.ant_manager import AntManager
from ants.ant import AntType
from pheromones.pheromone_manager import PheromoneManager
from rooms.room_manager import RoomManager
from rooms.room import Room, RoomType
from rooms.building_system import BuildingSystem
from world.dirt import DirtManager
from core.config import get_config


@dataclass
class Colony:
    """
    Main colony management class.
    
    Coordinates all colony systems:
    - Ant population (workers, soldiers, nurses, queen)
    - Pheromone networks (food, home, fear, interaction)
    - Room management (warehouse, nursery, barracks, queen chamber)
    - Building projects (automatic expansion)
    - Resource storage (food, water)
    
    Attributes:
        ant_manager: Manages all ants
        pheromone_manager: Manages pheromone grid
        room_manager: Manages rooms
        building_system: Manages construction
        dirt_manager: Manages dug dirt
        entrance_position: Colony entrance on surface
        colony_id: Unique identifier
    """
    
    ant_manager: AntManager = field(default_factory=AntManager)
    pheromone_manager: PheromoneManager = field(default_factory=PheromoneManager)
    room_manager: RoomManager = field(default_factory=RoomManager)
    building_system: BuildingSystem = field(default_factory=BuildingSystem)
    dirt_manager: DirtManager = field(default_factory=DirtManager)
    entrance_position: Tuple[int, int] = (0, 0)
    colony_id: int = 0
    
    # Colony statistics
    total_food_collected: int = 0
    total_water_collected: int = 0
    total_dirt_dug: int = 0
    enemies_killed: int = 0
    
    # Expansion settings
    last_expansion_check: float = 0.0
    expansion_check_interval: float = 5.0  # Seconds between checks
    
    def initialize(self, entrance_x: int, entrance_y: int,
                   num_workers: int = 5, num_soldiers: int = 2,
                   num_nurses: int = 2) -> None:
        """
        Initialize a new colony.
        
        Args:
            entrance_x: Entrance X coordinate (surface)
            entrance_y: Entrance Y coordinate (surface)
            num_workers: Starting workers
            num_soldiers: Starting soldiers
            num_nurses: Starting nurses
        """
        self.entrance_position = (entrance_x, entrance_y)
        
        # Initialize rooms first (so ants have places to go)
        self.room_manager.initialize_colony(entrance_x, entrance_y)
        
        # Connect building system to ant manager
        self.ant_manager.set_building_system(self.building_system)
        
        # Connect dirt manager to ant manager
        self.ant_manager.set_dirt_manager(self.dirt_manager)
        
        # Initialize ants (queen chamber is below entrance)
        queen_x = float(entrance_x)
        queen_y = float(entrance_y - 5)  # Underground (5 tiles below surface entrance)
        
        # Pass entrance_position explicitly - this is the SURFACE entrance
        self.ant_manager.initialize_colony(
            queen_x, queen_y,
            num_workers, num_soldiers, num_nurses,
            entrance_position=self.entrance_position  # Surface entrance!
        )
        
        # Leave initial home pheromone at entrance
        self.pheromone_manager.add_pheromone(
            entrance_x, entrance_y,
            __import__('pheromones.pheromone', fromlist=['PheromoneType']).PheromoneType.HOME_PATH,
            1.0, level=0
        )
    
    def update(self, dt: float, world, enemy_manager=None) -> None:
        """
        Update all colony systems.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            enemy_manager: Enemy manager instance
        """
        # Update pheromones (decay and diffusion)
        self.pheromone_manager.update(dt)
        
        # Update ants (behavior, movement, needs)
        self.ant_manager.update(
            dt, world, self.pheromone_manager,
            self.room_manager, enemy_manager
        )
        
        # Update expansion check timer
        self.last_expansion_check += dt
        
        # Check for auto-expansion needs periodically
        if self.last_expansion_check >= self.expansion_check_interval:
            self.last_expansion_check = 0.0
            self._check_expansion_needs()
        
        # Process building tasks
        self._process_building_tasks()
        
        # Update statistics
        self._update_statistics()
    
    def _check_expansion_needs(self) -> None:
        """Check if colony needs to expand rooms."""
        config = get_config().room
        
        # Check warehouse capacity
        warehouses = self.room_manager.get_rooms_by_type(RoomType.WAREHOUSE)
        if warehouses:
            total_storage = sum(w.total_storage for w in warehouses)
            total_capacity = sum(w.capacity for w in warehouses)
            
            if total_capacity > 0 and total_storage / total_capacity > 0.8:
                # Need new warehouse
                self._plan_new_room(RoomType.WAREHOUSE)
        else:
            # No warehouse - need one
            self._plan_new_room(RoomType.WAREHOUSE)
        
        # Check nursery need
        if self.ant_manager.queen:
            egg_count = len(self.ant_manager.queen.ready_eggs)
            nurseries = self.room_manager.get_rooms_by_type(RoomType.NURSERY)
            
            if egg_count > 5 and len(nurseries) == 0:
                self._plan_new_room(RoomType.NURSERY)
        
        # Check barracks need based on soldier count
        soldiers = self.ant_manager.soldier_count
        barracks = self.room_manager.get_rooms_by_type(RoomType.BARRACKS)
        if soldiers > 5 and len(barracks) == 0:
            self._plan_new_room(RoomType.BARRACKS)
    
    def _plan_new_room(self, room_type: RoomType) -> None:
        """
        Plan construction of a new room.
        
        Args:
            room_type: Type of room to build
        """
        config = get_config().room
        
        # Find position near existing rooms
        center_x, center_y = self.entrance_position
        
        # Offset based on room type
        if room_type == RoomType.WAREHOUSE:
            offset_x = random.randint(5, 15)
            offset_y = random.randint(-15, -5)
            room = Room.create_warehouse(
                center_x + offset_x, center_y + offset_y,
                config.warehouse_width, config.warehouse_height
            )
        elif room_type == RoomType.NURSERY:
            offset_x = random.randint(-15, -5)
            offset_y = random.randint(-15, -5)
            room = Room.create_nursery(
                center_x + offset_x, center_y + offset_y,
                config.nursery_width, config.nursery_height
            )
        elif room_type == RoomType.BARRACKS:
            offset_x = random.randint(-10, 10)
            offset_y = random.randint(-20, -10)
            room = Room.create_barracks(
                center_x + offset_x, center_y + offset_y,
                config.barracks_width, config.barracks_height
            )
        elif room_type == RoomType.QUEEN_CHAMBER:
            room = Room.create_queen_chamber(
                center_x, center_y - 5,
                config.queen_chamber_width, config.queen_chamber_height
            )
        else:
            return
        
        # Add room to manager
        self.room_manager.add_room(room)
        
        # Create building plan with tunnel connection
        self.building_system.create_room_plan(room, self.entrance_position)
    
    def _process_building_tasks(self) -> None:
        """Process active building tasks."""
        # Get next task if available
        task_info = self.building_system.get_next_task()
        if task_info:
            plan, task = task_info
            # Task will be picked up by workers through building_system
    
    def _update_statistics(self) -> None:
        """Update colony statistics."""
        # Count total storage
        warehouses = self.room_manager.get_rooms_by_type(RoomType.WAREHOUSE)
        self.total_food_collected = sum(
            w.get_resource('food') for w in warehouses
        )
        self.total_water_collected = sum(
            w.get_resource('water') for w in warehouses
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Get colony status for UI."""
        return {
            'population': self.ant_manager.population,
            'workers': self.ant_manager.worker_count,
            'soldiers': self.ant_manager.soldier_count,
            'nurses': self.ant_manager.nurse_count,
            'has_queen': self.ant_manager.queen is not None,
            'queen_eggs': len(self.ant_manager.queen.ready_eggs) if self.ant_manager.queen else 0,
            'food': self.total_food_collected,
            'water': self.total_water_collected,
            'rooms': len(self.room_manager.rooms),
            'build_tasks': self.building_system.get_total_tasks(),
        }
    
    def get_ant_at(self, x: int, y: int, level: int = None) -> Optional[Any]:
        """Get ant at position."""
        ants = self.ant_manager.get_ants_in_radius(x, y, 1.0, level)
        return ants[0] if ants else None
    
    def get_room_at(self, x: int, y: int, level: int = 1) -> Optional[Room]:
        """Get room at position."""
        return self.room_manager.get_room_at(x, y, level)
    
    def add_resource(self, resource_type: str, amount: int) -> bool:
        """
        Add resource to colony storage.
        
        Args:
            resource_type: Type of resource
            amount: Amount to add
            
        Returns:
            True if successful
        """
        warehouse = self.room_manager.get_warehouse_with_space(level=1)
        if warehouse:
            warehouse.add_resource(resource_type, amount)
            return True
        return False
    
    def get_total_resource(self, resource_type: str) -> int:
        """Get total amount of a resource."""
        return self.room_manager.get_total_storage(resource_type)
    
    def on_enemy_attack(self, x: int, y: int, level: int) -> None:
        """
        Handle enemy attack - leave fear pheromone.
        
        Args:
            x: Attack X coordinate
            y: Attack Y coordinate
            level: Level of attack
        """
        from pheromones.pheromone import PheromoneType
        self.pheromone_manager.add_pheromone(
            x, y, PheromoneType.FEAR, 1.0, level
        )
    
    def on_enemy_killed(self) -> None:
        """Record enemy killed."""
        self.enemies_killed += 1
    
    @property
    def statistics(self) -> Dict[str, Any]:
        """Get colony statistics for UI (alias for get_status)."""
        return self.get_status()
