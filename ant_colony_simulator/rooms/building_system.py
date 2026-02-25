"""
Building System Module - Construction planning and execution
"""

from typing import List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto

from rooms.room import Room, RoomType
from world.tile import Tile, TileType


class BuildTaskType(Enum):
    """Types of building tasks."""
    DIG = auto()
    BUILD_ROOM = auto()
    BUILD_TUNNEL = auto()
    BUILD_SHAFT = auto()


@dataclass
class BuildTask:
    """
    Represents a single building task.
    
    Attributes:
        task_type: Type of building task
        x: X coordinate
        y: Y coordinate
        level: Level number
        target_tile: What tile type to create
        is_complete: Whether task is done
        assigned_ant: ID of ant assigned to this task
    """
    
    task_type: BuildTaskType
    x: int
    y: int
    level: int
    target_tile: TileType = TileType.TUNNEL
    is_complete: bool = False
    assigned_ant: Optional[int] = None


@dataclass
class BuildingPlan:
    """
    A plan for constructing a room or tunnel.
    
    Attributes:
        tasks: List of build tasks
        room: Room being built (if applicable)
        priority: Priority level (higher = more important)
        is_player_initiated: Whether player created this plan
    """
    
    tasks: List[BuildTask] = field(default_factory=list)
    room: Optional[Room] = None
    priority: int = 0
    is_player_initiated: bool = False
    
    def add_task(self, task: BuildTask) -> None:
        """Add a task to the plan."""
        self.tasks.append(task)
        
    def get_next_task(self) -> Optional[BuildTask]:
        """Get the next incomplete task."""
        for task in self.tasks:
            if not task.is_complete:
                return task
        return None
    
    def mark_complete(self, x: int, y: int) -> None:
        """Mark a task at position as complete."""
        for task in self.tasks:
            if task.x == x and task.y == y:
                task.is_complete = True
                break
                
    @property
    def progress(self) -> float:
        """Get completion progress (0.0 to 1.0)."""
        if not self.tasks:
            return 1.0
        complete = sum(1 for t in self.tasks if t.is_complete)
        return complete / len(self.tasks)
    
    @property
    def is_complete(self) -> bool:
        """Check if all tasks are complete."""
        return all(t.is_complete for t in self.tasks)


@dataclass
class BuildingSystem:
    """
    System for planning and executing construction.
    
    Handles:
    - Creating building plans
    - Assigning workers to tasks
    - Tracking construction progress
    
    Attributes:
        plans: List of active building plans
        completed_plans: Count of completed plans
    """
    
    plans: List[BuildingPlan] = field(default_factory=list)
    completed_plans: int = 0
    
    def create_room_plan(self, room: Room, entrance_pos: Tuple[int, int] = None) -> BuildingPlan:
        """
        Create a building plan for a room with connecting tunnel.
        
        Args:
            room: Room to build
            entrance_pos: Colony entrance position for tunnel connection
            
        Returns:
            Building plan
        """
        plan = BuildingPlan(room=room)
        
        # First, create tunnel tasks from entrance to room center
        if entrance_pos:
            room_center = room.center
            tunnel_plan = self.create_tunnel_plan(
                entrance_pos[0], entrance_pos[1],
                room_center[0], room_center[1],
                room.level
            )
            # Add tunnel tasks to room plan with higher priority
            for task in tunnel_plan.tasks:
                task.task_type = BuildTaskType.BUILD_TUNNEL
                task.target_tile = TileType.TUNNEL
                plan.tasks.insert(0, task)  # Tunnel first
        
        # Create dig tasks for each tile in room
        for x, y in room.tiles:
            task = BuildTask(
                task_type=BuildTaskType.BUILD_ROOM,
                x=x,
                y=y,
                level=room.level,
                target_tile=TileType.ROOM
            )
            plan.add_task(task)
            
        self.plans.append(plan)
        return plan
    
    def create_tunnel_plan(self, start_x: int, start_y: int,
                          end_x: int, end_y: int,
                          level: int = 1) -> BuildingPlan:
        """
        Create a plan for a tunnel between two points.
        
        Args:
            start_x: Start X coordinate
            start_y: Start Y coordinate
            end_x: End X coordinate
            end_y: End Y coordinate
            level: Level number
            
        Returns:
            Building plan
        """
        plan = BuildingPlan()
        
        # Simple straight-line tunnel
        # Use Bresenham's line algorithm
        dx = abs(end_x - start_x)
        dy = abs(end_y - start_y)
        x, y = start_x, start_y
        sx = 1 if start_x < end_x else -1
        sy = 1 if start_y < end_y else -1
        
        if dx > dy:
            err = dx / 2
            while x != end_x:
                task = BuildTask(
                    task_type=BuildTaskType.BUILD_TUNNEL,
                    x=x,
                    y=y,
                    level=level,
                    target_tile=TileType.TUNNEL
                )
                plan.add_task(task)
                err -= dy
                if err < 0:
                    y += sy
                    err += dx
                x += sx
        else:
            err = dy / 2
            while y != end_y:
                task = BuildTask(
                    task_type=BuildTaskType.BUILD_TUNNEL,
                    x=x,
                    y=y,
                    level=level,
                    target_tile=TileType.TUNNEL
                )
                plan.add_task(task)
                err -= dx
                if err < 0:
                    x += sx
                    err += dy
                y += sy
                
        # Add final tile
        task = BuildTask(
            task_type=BuildTaskType.BUILD_TUNNEL,
            x=end_x,
            y=end_y,
            level=level,
            target_tile=TileType.TUNNEL
        )
        plan.add_task(task)
        
        self.plans.append(plan)
        return plan
    
    def create_shaft_plan(self, x: int, y: int,
                         from_level: int, to_level: int) -> BuildingPlan:
        """
        Create a plan for a vertical shaft between levels.
        
        Args:
            x: X coordinate
            y: Y coordinate
            from_level: Starting level
            to_level: Target level
            
        Returns:
            Building plan
        """
        plan = BuildingPlan()
        
        min_level = min(from_level, to_level)
        max_level = max(from_level, to_level)
        
        for level in range(min_level, max_level + 1):
            task = BuildTask(
                task_type=BuildTaskType.BUILD_SHAFT,
                x=x,
                y=y,
                level=level,
                target_tile=TileType.TUNNEL
            )
            plan.add_task(task)
            
        self.plans.append(plan)
        return plan
    
    def get_plan_for_position(self, x: int, y: int, 
                              level: int) -> Optional[Tuple[BuildingPlan, BuildTask]]:
        """
        Get a plan and task for a specific position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
            
        Returns:
            Tuple of (plan, task) or None
        """
        for plan in self.plans:
            for task in plan.tasks:
                if (task.x == x and task.y == y and 
                    task.level == level and not task.is_complete):
                    return (plan, task)
        return None
    
    def get_next_task(self) -> Optional[Tuple[BuildingPlan, BuildTask]]:
        """
        Get the next available building task.
        
        Returns:
            Tuple of (plan, task) or None
        """
        # Sort plans by priority
        sorted_plans = sorted(self.plans, key=lambda p: -p.priority)
        
        for plan in sorted_plans:
            task = plan.get_next_task()
            if task and task.assigned_ant is None:
                return (plan, task)
                
        return None
    
    def assign_task(self, task: BuildTask, ant_id: int) -> None:
        """
        Assign an ant to a task.
        
        Args:
            task: Task to assign
            ant_id: Ant's ID
        """
        task.assigned_ant = ant_id
        
    def unassign_task(self, task: BuildTask) -> None:
        """
        Remove assignment from a task.
        
        Args:
            task: Task to unassign
        """
        task.assigned_ant = None
        
    def complete_task(self, plan: BuildingPlan, task: BuildTask) -> None:
        """
        Mark a task as complete.
        
        Args:
            plan: Plan containing task
            task: Task to complete
        """
        task.is_complete = True
        task.assigned_ant = None
        
        # Check if plan is complete
        if plan.is_complete:
            self.plans.remove(plan)
            self.completed_plans += 1
            
    def cancel_plan(self, plan: BuildingPlan) -> None:
        """
        Cancel a building plan.
        
        Args:
            plan: Plan to cancel
        """
        if plan in self.plans:
            self.plans.remove(plan)
    
    def add_dig_task(self, x: int, y: int, level: int) -> bool:
        """
        Add a single dig task at the specified position.
        Used for 'Dig here' context menu option.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
            
        Returns:
            True if task was added
        """
        # Create a simple plan with just one dig task
        plan = BuildingPlan(is_player_initiated=True)
        plan.priority = 10  # High priority for player-initiated digs
        
        task = BuildTask(
            task_type=BuildTaskType.DIG,
            x=x,
            y=y,
            level=level,
            target_tile=TileType.TUNNEL
        )
        plan.add_task(task)
        
        self.plans.append(plan)
        return True
            
    def get_active_plan_count(self) -> int:
        """Get number of active plans."""
        return len(self.plans)
    
    def get_total_tasks(self) -> int:
        """Get total number of pending tasks."""
        total = 0
        for plan in self.plans:
            total += sum(1 for t in plan.tasks if not t.is_complete)
        return total
    
    def start_room_project(self, x: int, y: int, room_type: str,
                          world, room_manager) -> bool:
        """
        Start a new room building project at the specified position.
        
        Args:
            x: Starting X coordinate
            y: Starting Y coordinate
            room_type: Type of room to build ('warehouse', 'nursery', etc.)
            world: World instance
            room_manager: Room manager instance
            
        Returns:
            True if project was started successfully
        """
        from core.config import get_config
        config = get_config().room
        
        # Determine room size based on type
        room_type_map = {
            'warehouse': (RoomType.WAREHOUSE, config.warehouse_width, config.warehouse_height),
            'nursery': (RoomType.NURSERY, config.nursery_width, config.nursery_height),
            'queen_chamber': (RoomType.QUEEN_CHAMBER, config.queen_chamber_width, config.queen_chamber_height),
            'barracks': (RoomType.BARRACKS, config.barracks_width, config.barracks_height),
        }
        
        if room_type not in room_type_map:
            return False
            
        rtype, width, height = room_type_map[room_type]
        
        # Check if area is valid for building
        level = world.current_level if world else 1
        
        # Create room
        room = Room(
            room_type=rtype,
            x=x,
            y=y,
            width=width,
            height=height,
            level=level
        )
        
        # Add room to manager
        room_manager.add_room(room)
        
        # Create building plan
        self.create_room_plan(room)
        
        return True
