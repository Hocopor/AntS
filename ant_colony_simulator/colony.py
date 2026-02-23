"""
Colony Module - Main colony management class
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict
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
    - Ant population
    - Pheromone networks
    - Room management
    - Building projects
    - Resource storage
    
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
    
    def initialize(self, entrance_x: int, entrance_y: int,
                   num_workers: int = 5, num_soldiers: int = 2,
                   num_nurses: int = 2) -> None:
        """
        Initialize a new colony.
        
        Args:
            entrance_x: Entrance X coordinate
            entrance_y: Entrance Y coordinate
            num_workers: Starting workers
            num_soldiers: Starting soldiers
            num_nurses: Starting nurses
        """
        self.entrance_position = (entrance_x, entrance_y)
        
        # Initialize rooms
        self.room_manager.initialize_colony(entrance_x, entrance_y)
        
        # Initialize ants (queen chamber is below entrance)
        queen_x = float(entrance_x)
        queen_y = float(entrance_y - 5)  # Underground
        
        self.ant_manager.initialize_colony(
            queen_x, queen_y,
            num_workers, num_soldiers, num_nurses
        )
        
        # Set entrance for ant manager
        self.ant_manager.entrance_position = self.entrance_position
    
    def update(self, dt: float, world, enemy_manager=None) -> None:
        """
        Update all colony systems.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            enemy_manager: Enemy manager instance
        """
        # Update pheromones
        self.pheromone_manager.update(dt)
        
        # Update ants
        self.ant_manager.update(
            dt, world, self.pheromone_manager,
            self.room_manager, enemy_manager
        )
        
        # Check for auto-expansion needs
        self._check_expansion_needs()
        
        # Process building tasks
        self._process_building_tasks()
    
    def _check_expansion_needs(self) -> None:
        """Check if colony needs to expand rooms."""
        config = get_config().room
        
        # Check warehouse capacity
        warehouses = self.room_manager.get_rooms_by_type(RoomType.WAREHOUSE)
        total_storage = sum(w.total_storage for w in warehouses)
        total_capacity = sum(w.capacity for w in warehouses)
        
        if total_capacity > 0 and total_storage / total_capacity > config.warehouse_expand_threshold:
            # Need new warehouse
            self._plan_new_room(RoomType.WAREHOUSE)
        
        # Check nursery need
        if self.ant_manager.queen:
            egg_count = len(self.ant_manager.queen.ready_eggs)
            nurseries = self.room_manager.get_rooms_by_type(RoomType.NURSERY)
            total_care_capacity = sum(config.nursery_capacity for _ in nurseries)
            
            if egg_count > config.nursery_need_threshold and len(nurseries) == 0:
                self._plan_new_room(RoomType.NURSERY)
    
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
            offset_y = random.randint(-10, -5)
            room = Room.create_warehouse(
                center_x + offset_x, center_y + offset_y,
                config.warehouse_width, config.warehouse_height
            )
        elif room_type == RoomType.NURSERY:
            offset_x = random.randint(-15, -5)
            offset_y = random.randint(-10, -5)
            room = Room.create_nursery(
                center_x + offset_x, center_y + offset_y,
                config.nursery_width, config.nursery_height
            )
        elif room_type == RoomType.BARRACKS:
            offset_x = random.randint(-5, 5)
            offset_y = random.randint(-15, -10)
            room = Room.create_barracks(
                center_x + offset_x, center_y + offset_y,
                config.barracks_width, config.barracks_height
            )
        else:
            return
        
        # Add room to manager
        self.room_manager.add_room(room)
        
        # Create building plan
        self.building_system.create_room_plan(room)
    
    def _process_building_tasks(self) -> None:
        """Process active building tasks."""
        # Get next task
        task_info = self.building_system.get_next_task()
        if not task_info:
            return
        
        plan, task = task_info
        
        # Find idle worker to assign
        idle_workers = self.ant_manager.get_idle_workers()
        if not idle_workers:
            return
        
        worker = idle_workers[0]
        behavior = self.ant_manager.get_behavior(worker)
        if behavior:
            from world.tile import TileType
            behavior.assign_build_task(task.x, task.y, task.target_tile)
            self.building_system.assign_task(task, worker._id)
    
    def add_resource(self, resource_type: str, amount: int) -> int:
        """
        Add resources to colony storage.
        
        Args:
            resource_type: Type of resource
            amount: Amount to add
            
        Returns:
            Amount actually stored
        """
        warehouse = self.room_manager.get_warehouse_with_space(level=1)
        if not warehouse:
            return 0
        
        stored = warehouse.add_resource(resource_type, amount)
        
        if resource_type == 'food':
            self.total_food_collected += stored
        elif resource_type == 'water':
            self.total_water_collected += stored
        
        return stored
    
    def get_resource(self, resource_type: str, amount: int) -> int:
        """
        Get resources from colony storage.
        
        Args:
            resource_type: Type of resource
            amount: Amount to get
            
        Returns:
            Amount actually retrieved
        """
        warehouse = self.room_manager.get_warehouse_with_resource(resource_type, level=1)
        if not warehouse:
            return 0
        
        return warehouse.remove_resource(resource_type, amount)
    
    def get_total_resources(self, resource_type: str) -> int:
        """Get total amount of a resource in storage."""
        return self.room_manager.get_total_storage(resource_type)
    
    def record_dig(self, amount: int = 1) -> None:
        """Record dirt dug."""
        self.total_dirt_dug += amount
    
    def record_enemy_kill(self) -> None:
        """Record enemy killed."""
        self.enemies_killed += 1
    
    def create_tunnel_to_surface(self, world, from_x: int, from_y: int, 
                                  level: int = 1) -> None:
        """
        Create a vertical tunnel to surface.
        
        Args:
            world: World instance
            from_x: Starting X coordinate
            from_y: Starting Y coordinate
            level: Starting level
        """
        from world.tile import Tile, TileType
        
        # Create vertical shaft
        for l in range(level, 0, -1):
            world.set_tile(from_x, from_y, Tile(type=TileType.TUNNEL, level=l), level_id=l)
        
        # Create entrance on surface
        world.set_tile(from_x, from_y, Tile(type=TileType.ENTRANCE, level=0), level_id=0)
    
    @property
    def population(self) -> int:
        """Get total population."""
        return self.ant_manager.population
    
    @property
    def population_by_type(self) -> Dict[AntType, int]:
        """Get population by type."""
        return self.ant_manager.population_by_type
    
    @property
    def room_count(self) -> int:
        """Get number of rooms."""
        return self.room_manager.room_count
    
    @property
    def statistics(self) -> Dict:
        """Get colony statistics."""
        return {
            'population': self.population,
            'population_by_type': {k.name: v for k, v in self.population_by_type.items()},
            'rooms': self.room_count,
            'food_stored': self.get_total_resources('food'),
            'water_stored': self.get_total_resources('water'),
            'food_collected': self.total_food_collected,
            'water_collected': self.total_water_collected,
            'dirt_dug': self.total_dirt_dug,
            'enemies_killed': self.enemies_killed,
            'active_build_tasks': self.building_system.get_total_tasks()
        }
