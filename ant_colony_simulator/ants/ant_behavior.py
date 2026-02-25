"""
Ant Behavior Module - AI behavior system for ants

Implements realistic ant behavior according to technical specification:
- Workers: forage on surface, carry food to storage, dig tunnels
- Soldiers: guard entrance, respond to fear pheromone, attack enemies
- Nurses: care for eggs, feed larvae, move eggs to nursery
- Queen: lay eggs, signal needs via interaction pheromone
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict, Any
from enum import Enum, auto
import math
import random

from ants.ant import Ant, AntType, AntState
from ants.worker_ant import WorkerAnt
from ants.soldier_ant import SoldierAnt
from ants.nurse_ant import NurseAnt, Egg
from ants.queen_ant import QueenAnt
from pheromones.pheromone import PheromoneType
from world.tile import TileType
from core.config import get_config


class TaskType(Enum):
    """Types of tasks ants can perform."""
    NONE = auto()
    # Worker tasks
    FORAGE = auto()           # Search for food on surface
    RETURN_WITH_FOOD = auto() # Return to colony with food
    DIG = auto()              # Dig tunnels/rooms
    BUILD = auto()            # Build structures
    CARRY_FOOD = auto()       # Carry food to storage
    CARRY_WATER = auto()      # Carry water to storage
    CARRY_DIRT = auto()       # Carry dirt to surface
    FEED_QUEEN = auto()       # Bring food to queen
    WATER_QUEEN = auto()      # Bring water to queen
    GO_TO_SURFACE = auto()    # Navigate to surface level
    GO_UNDERGROUND = auto()   # Navigate to underground
    # Soldier tasks
    GUARD_ENTRANCE = auto()   # Guard at entrance (surface)
    GUARD_INSIDE = auto()     # Guard inside colony
    PATROL = auto()           # Patrol near entrance
    ATTACK = auto()           # Attack enemy
    RESPOND_ALARM = auto()    # Respond to fear pheromone
    RETREAT = auto()          # Retreat when overwhelmed
    # Nurse tasks
    CARE_EGGS = auto()        # Care for eggs/larvae
    FEED_LARVAE = auto()      # Feed hungry larvae
    MOVE_EGGS = auto()        # Move eggs to nursery
    CHECK_QUEEN = auto()      # Check queen for eggs
    GET_FOOD_FOR_LARVAE = auto()  # Get food from warehouse


class WorkerState(Enum):
    """Internal states for worker behavior."""
    IDLE = auto()
    GOING_TO_SURFACE = auto()
    SEARCHING_FOOD = auto()
    FOUND_FOOD = auto()
    RETURNING_HOME = auto()
    STORING_FOOD = auto()
    DIGGING = auto()
    CARRYING_DIRT = auto()
    EATING = auto()
    DRINKING = auto()


class SoldierState(Enum):
    """Internal states for soldier behavior."""
    IDLE = auto()
    GUARDING_ENTRANCE = auto()
    GUARDING_INSIDE = auto()
    PATROLLING = auto()
    RESPONDING_TO_ALARM = auto()
    ATTACKING = auto()
    RETREATING = auto()


class NurseState(Enum):
    """Internal states for nurse behavior."""
    IDLE = auto()
    GOING_TO_QUEEN = auto()
    PICKING_UP_EGG = auto()
    CARRYING_EGG = auto()
    GOING_TO_NURSERY = auto()
    CARING_FOR_LARVAE = auto()
    GETTING_FOOD = auto()
    FEEDING_LARVAE = auto()


@dataclass
class AntBehavior:
    """
    AI behavior system for ants.
    
    Handles decision making and task execution for all ant types.
    
    Attributes:
        ant: The ant this behavior controls
        current_task: Current task being performed
        task_target: Target position or entity for current task
        task_data: Additional data for the current task
        path: Current path being followed
    """
    
    ant: Ant
    current_task: TaskType = TaskType.NONE
    task_target: Optional[Tuple[float, float]] = None
    task_data: Dict[str, Any] = field(default_factory=dict)
    path: List[Tuple[int, int]] = field(default_factory=list)
    
    # Internal state machine - IMPORTANT: Must match enum values (start from 1, not 0!)
    internal_state: int = field(default_factory=lambda: WorkerState.IDLE.value)
    
    # Exploration
    explore_target: Optional[Tuple[float, float]] = None
    explore_timer: float = 0.0
    
    # Digging
    dig_target: Optional[Tuple[int, int]] = None
    
    # Combat
    attack_target: Optional[Any] = None
    flee_timer: float = 0.0
    
    # State timers
    state_timer: float = 0.0
    
    # For soldiers - guard duty
    is_entrance_guard: bool = False
    
    # For workers - carrying dirt
    dirt_deposited: bool = False
    
    def update(self, dt: float, world, pheromone_manager, 
               room_manager, ant_manager, enemy_manager) -> None:
        """
        Update ant behavior.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            pheromone_manager: Pheromone manager instance
            room_manager: Room manager instance
            ant_manager: Ant manager instance
            enemy_manager: Enemy manager instance
        """
        if not self.ant.is_alive:
            return
        
        # Update state timer
        self.state_timer += dt
        
        # Check critical needs first (hunger/thirst)
        if self._check_critical_needs(world, room_manager, pheromone_manager):
            return
        
        # Check for fear pheromone (except soldiers who respond to it)
        if self.ant.ant_type != AntType.SOLDIER:
            if self._check_fear_pheromone(pheromone_manager):
                return
        
        # Type-specific behavior
        if self.ant.ant_type == AntType.WORKER:
            self._update_worker(dt, world, pheromone_manager, room_manager, ant_manager)
        elif self.ant.ant_type == AntType.SOLDIER:
            self._update_soldier(dt, world, pheromone_manager, room_manager, ant_manager, enemy_manager)
        elif self.ant.ant_type == AntType.NURSE:
            self._update_nurse(dt, world, pheromone_manager, room_manager, ant_manager)
        elif self.ant.ant_type == AntType.QUEEN:
            self._update_queen(dt, ant_manager, pheromone_manager, room_manager)
        
        # Move ant towards task target if set
        self._move_towards_target(dt)
    
    def _check_critical_needs(self, world, room_manager, pheromone_manager) -> bool:
        """Check and handle critical hunger/thirst."""
        config = get_config().ant
        
        # Check if ant needs to eat/drink
        needs_food = self.ant.hunger >= config.critical_hunger
        needs_water = self.ant.thirst >= config.critical_thirst
        
        if needs_food or needs_water:
            # Find warehouse with resources
            if needs_food:
                warehouse = room_manager.get_warehouse_with_resource('food', self.ant.level)
                if warehouse:
                    self.current_task = TaskType.CARRY_FOOD
                    self.task_target = warehouse.center
                    self.task_data['need'] = 'food'
                    self.ant.state = AntState.MOVING
                    
                    # Check if at warehouse - eat
                    if warehouse.contains(int(self.ant.x), int(self.ant.y)):
                        food_available = warehouse.get_resource('food')
                        if food_available > 0:
                            to_eat = min(food_available, self.ant.hunger)
                            warehouse.remove_resource('food', to_eat)
                            self.ant.eat(to_eat)
                            self.current_task = TaskType.NONE
                    return True
            
            if needs_water:
                warehouse = room_manager.get_warehouse_with_resource('water', self.ant.level)
                if warehouse:
                    self.current_task = TaskType.CARRY_WATER
                    self.task_target = warehouse.center
                    self.task_data['need'] = 'water'
                    self.ant.state = AntState.MOVING
                    
                    # Check if at warehouse - drink
                    if warehouse.contains(int(self.ant.x), int(self.ant.y)):
                        water_available = warehouse.get_resource('water')
                        if water_available > 0:
                            to_drink = min(water_available, self.ant.thirst)
                            warehouse.remove_resource('water', to_drink)
                            self.ant.drink(to_drink)
                            self.current_task = TaskType.NONE
                    return True
        
        return False
    
    def _check_fear_pheromone(self, pheromone_manager) -> bool:
        """Check for fear pheromone and flee if detected."""
        fear = pheromone_manager.get_strongest_in_radius(
            int(self.ant.x), int(self.ant.y),
            radius=5, pheromone_type=PheromoneType.FEAR,
            level=self.ant.level
        )
        
        if fear and fear.strength > 0.2:
            # Flee towards colony entrance
            self.ant.state = AntState.FLEEING
            self.current_task = TaskType.NONE
            
            # Get gradient away from fear source
            dx = self.ant.x - fear.x
            dy = self.ant.y - fear.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0:
                # Flee away from fear, towards entrance
                entrance = self.ant._entrance_position
                self.task_target = (float(entrance[0]), float(entrance[1]))
            return True
        
        return False
    
    def _move_towards_target(self, dt: float) -> None:
        """
        Move ant towards current task_target.
        This is the actual movement implementation.
        """
        if self.task_target is None:
            return
        
        ant = self.ant
        target_x, target_y = self.task_target
        
        # Calculate direction to target
        dx = target_x - ant.x
        dy = target_y - ant.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance < 0.1:
            # Reached target
            return
        
        # Normalize direction
        if distance > 0:
            dx /= distance
            dy /= distance
        
        # Move ant
        speed = ant.speed * dt
        ant.x += dx * speed
        ant.y += dy * speed
        
        # Update ant state to moving if not already
        if ant.state == AntState.IDLE:
            ant.state = AntState.MOVING
    
    # ==================== WORKER BEHAVIOR ====================
    
    def _update_worker(self, dt: float, world, pheromone_manager,
                       room_manager, ant_manager) -> None:
        """
        Update worker ant behavior.
        
        Worker lifecycle:
        1. Start in colony (underground)
        2. Go to surface through vertical tunnel
        3. Wander on surface searching for food
        4. When food found: pick up, leave food pheromone, return home
        5. Store food in warehouse
        6. If hungry/thirsty: go to warehouse and eat/drink
        7. If dig task assigned: dig and carry dirt to surface
        """
        worker = self.ant
        
        # FIX: Ensure valid internal_state (0 is invalid!)
        if self.internal_state == 0:
            self.internal_state = WorkerState.IDLE.value
        
        # State machine for worker behavior
        if self.internal_state == WorkerState.IDLE.value:
            self._worker_start_task(world, pheromone_manager, room_manager, ant_manager)
        
        elif self.internal_state == WorkerState.GOING_TO_SURFACE.value:
            self._worker_go_to_surface(dt, world, pheromone_manager)
        
        elif self.internal_state == WorkerState.SEARCHING_FOOD.value:
            self._worker_search_food(dt, world, pheromone_manager, room_manager)
        
        elif self.internal_state == WorkerState.FOUND_FOOD.value:
            self._worker_found_food(pheromone_manager, room_manager)
        
        elif self.internal_state == WorkerState.RETURNING_HOME.value:
            self._worker_return_home(dt, pheromone_manager, room_manager)
        
        elif self.internal_state == WorkerState.STORING_FOOD.value:
            self._worker_store_food(dt, room_manager, pheromone_manager)
        
        elif self.internal_state == WorkerState.DIGGING.value:
            self._worker_dig(dt, world, pheromone_manager, room_manager)
        
        elif self.internal_state == WorkerState.CARRYING_DIRT.value:
            self._worker_carry_dirt(dt, world, pheromone_manager)
        
        # Check for building tasks
        if self.current_task == TaskType.DIG and self.internal_state == WorkerState.IDLE.value:
            self.internal_state = WorkerState.DIGGING.value
    
    def _worker_start_task(self, world, pheromone_manager, room_manager, ant_manager):
        """Start a new task for worker."""
        worker = self.ant
        
        # Check if carrying something
        if worker.is_carrying:
            if worker.carrying == 'dirt':
                self.internal_state = WorkerState.CARRYING_DIRT.value
            else:
                self.internal_state = WorkerState.RETURNING_HOME.value
            return
        
        # Check for assigned dig task
        if self.current_task == TaskType.DIG and self.dig_target:
            self.internal_state = WorkerState.DIGGING.value
            return
        
        # Check for building system tasks
        building_system = getattr(ant_manager, 'building_system', None)
        if building_system:
            task_info = building_system.get_next_task()
            if task_info:
                plan, task = task_info
                building_system.assign_task(task, worker._id)
                self.dig_target = (task.x, task.y)
                self.current_task = TaskType.DIG
                self.task_data['build_task'] = task
                self.task_data['build_plan'] = plan
                self.internal_state = WorkerState.DIGGING.value
                return
        
        # Default: go forage on surface
        if worker.level > 0:
            # Need to go to surface first
            self.internal_state = WorkerState.GOING_TO_SURFACE.value
            self.current_task = TaskType.GO_TO_SURFACE
        else:
            # Already on surface, start searching
            self.internal_state = WorkerState.SEARCHING_FOOD.value
            self.current_task = TaskType.FORAGE
    
    def _worker_go_to_surface(self, dt, world, pheromone_manager):
        """Navigate worker to surface level."""
        worker = self.ant
        entrance = worker._entrance_position
        
        # Move towards entrance
        self.task_target = (float(entrance[0]), float(entrance[1]))
        worker.state = AntState.MOVING
        
        # Check if at entrance
        dist = math.sqrt((worker.x - entrance[0])**2 + (worker.y - entrance[1])**2)
        if dist < 1.5:
            # Switch to surface level
            worker.level = 0
            self.internal_state = WorkerState.SEARCHING_FOOD.value
            self.current_task = TaskType.FORAGE
            self.explore_timer = 0  # Reset exploration
            
            # Leave home pheromone at entrance
            pheromone_manager.leave_home_trail(int(worker.x), int(worker.y), 0)
    
    def _worker_search_food(self, dt, world, pheromone_manager, room_manager):
        """Search for food on surface."""
        worker = self.ant
        
        # Leave home trail while searching (helps find way back)
        if random.random() < 0.1:  # Don't leave too often
            pheromone_manager.leave_home_trail(int(worker.x), int(worker.y), 0)
        
        # Check for food pheromone to follow
        food_pheromone = pheromone_manager.get_strongest_in_radius(
            int(worker.x), int(worker.y),
            radius=8, pheromone_type=PheromoneType.FOOD,
            level=0  # Surface level
        )
        
        if food_pheromone and food_pheromone.strength > 0.1:
            # Follow food pheromone gradient
            gradient = pheromone_manager.get_gradient(
                int(worker.x), int(worker.y),
                PheromoneType.FOOD, 0, radius=5
            )
            if gradient != (0.0, 0.0):
                self.task_target = (
                    worker.x + gradient[0] * 3,
                    worker.y + gradient[1] * 3
                )
                worker.state = AntState.MOVING
        
        # Check for food at current position
        tile = world.get_tile(int(worker.x), int(worker.y), 0)
        if tile and tile.has_resource:
            resource_type, amount = world.harvest_resource(
                int(worker.x), int(worker.y), 0,
                min(5, worker.carry_capacity - worker.carrying_amount)
            )
            if amount > 0:
                worker.pick_up(resource_type, amount)
                self.internal_state = WorkerState.FOUND_FOOD.value
                self.current_task = TaskType.RETURN_WITH_FOOD
                
                # Leave strong food pheromone at food source
                pheromone_manager.add_pheromone(
                    int(worker.x), int(worker.y),
                    PheromoneType.FOOD, 0.8, 0
                )
                return
        
        # Random exploration if no pheromone to follow
        if self.explore_timer <= 0 or self.explore_target is None:
            # Pick new exploration target
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(10, 30)
            self.explore_target = (
                worker.x + math.cos(angle) * distance,
                worker.y + math.sin(angle) * distance
            )
            self.explore_timer = random.uniform(3.0, 8.0)
        else:
            self.explore_timer -= dt  # FIXED: Now dt is properly passed
        
        # Move towards exploration target
        if self.explore_target:
            self.task_target = self.explore_target
            worker.state = AntState.MOVING
    
    def _worker_found_food(self, pheromone_manager, room_manager):
        """Worker found food, start returning home."""
        worker = self.ant
        
        # Leave food pheromone trail while returning
        pheromone_manager.leave_food_trail(int(worker.x), int(worker.y), worker.level)
        
        # Start returning home
        self.internal_state = WorkerState.RETURNING_HOME.value
        self.current_task = TaskType.RETURN_WITH_FOOD
    
    def _worker_return_home(self, dt, pheromone_manager, room_manager):
        """Return to colony with food."""
        worker = self.ant
        
        # Leave food pheromone trail
        if random.random() < 0.2:
            pheromone_manager.leave_food_trail(int(worker.x), int(worker.y), worker.level)
        
        # If on surface, go to entrance
        if worker.level == 0:
            entrance = worker._entrance_position
            self.task_target = (float(entrance[0]), float(entrance[1]))
            worker.state = AntState.CARRYING
            
            # Check if at entrance
            dist = math.sqrt((worker.x - entrance[0])**2 + (worker.y - entrance[1])**2)
            if dist < 1.5:
                # Go underground
                worker.level = 1
                self.internal_state = WorkerState.STORING_FOOD.value
        else:
            # Underground - go to warehouse
            self.internal_state = WorkerState.STORING_FOOD.value
    
    def _worker_store_food(self, dt, room_manager, pheromone_manager):
        """Store food in warehouse."""
        worker = self.ant
        
        if not worker.is_carrying:
            self.internal_state = WorkerState.IDLE.value
            self.current_task = TaskType.NONE
            return
        
        # Find warehouse
        warehouse = room_manager.get_warehouse_with_space(worker.level)
        if not warehouse:
            # No warehouse - drop resource
            worker.drop()
            self.internal_state = WorkerState.IDLE.value
            return
        
        self.task_target = warehouse.center
        worker.state = AntState.CARRYING
        
        # Check if at warehouse
        if warehouse.contains(int(worker.x), int(worker.y)):
            # Store resource
            resource, amount = worker.drop()
            if resource and amount > 0:
                warehouse.add_resource(resource, amount)
            
            self.internal_state = WorkerState.IDLE.value
            self.current_task = TaskType.NONE
    
    def _worker_dig(self, dt, world, pheromone_manager, room_manager):
        """Execute digging task."""
        worker = self.ant
        
        if not self.dig_target:
            # Check for build task data
            build_task = self.task_data.get('build_task')
            if build_task:
                self.dig_target = (build_task.x, build_task.y)
            else:
                self.internal_state = WorkerState.IDLE.value
                self.current_task = TaskType.NONE
                return
        
        tx, ty = self.dig_target
        
        # Move to dig site
        self.task_target = (float(tx), float(ty))
        worker.state = AntState.MOVING
        
        # Check if at dig site
        dist = math.sqrt((worker.x - tx)**2 + (worker.y - ty)**2)
        if dist < 1.0:
            tile = world.get_tile(tx, ty, worker.level)
            if tile and tile.is_diggable:
                success, dirt_amount = world.dig_tile(tx, ty, worker.level, worker.dig_power)
                if success:
                    # Determine target tile type based on build task
                    build_task = self.task_data.get('build_task')
                    target_tile_type = TileType.TUNNEL
                    if build_task:
                        from rooms.building_system import BuildTaskType
                        if build_task.task_type == BuildTaskType.BUILD_ROOM:
                            target_tile_type = TileType.ROOM
                        elif build_task.task_type == BuildTaskType.BUILD_SHAFT:
                            target_tile_type = TileType.VERTICAL_TUNNEL
                    
                    # Change tile type in world
                    from world.tile import Tile
                    new_tile = Tile(type=target_tile_type, level=worker.level)
                    world.set_tile(tx, ty, new_tile, worker.level)
                    
                    # Pick up dirt
                    worker.pick_up('dirt', dirt_amount)
                    self.internal_state = WorkerState.CARRYING_DIRT.value
                    
                    # Mark build task as complete if applicable
                    build_plan = self.task_data.get('build_plan')
                    if build_task and build_plan:
                        build_task.is_complete = True
                        if build_plan.is_complete:
                            building_system = self.task_data.get('building_system')
                            if building_system:
                                building_system.complete_task(build_plan, build_task)
                    
                    self.dig_target = None
                    self.current_task = TaskType.CARRY_DIRT
                    
                    # Leave home pheromone
                    pheromone_manager.leave_home_trail(tx, ty, worker.level)
    
    def _worker_carry_dirt(self, dt, world, pheromone_manager):
        """Carry dirt to surface and create dirt pile."""
        worker = self.ant
        
        if not worker.is_carrying or worker.carrying != 'dirt':
            self.internal_state = WorkerState.IDLE.value
            self.current_task = TaskType.NONE
            return
        
        # Go to surface to deposit dirt
        if worker.level > 0:
            entrance = worker._entrance_position
            self.task_target = (float(entrance[0]), float(entrance[1]))
            worker.state = AntState.CARRYING
            
            dist = math.sqrt((worker.x - entrance[0])**2 + (worker.y - entrance[1])**2)
            if dist < 1.5:
                # Go to surface
                worker.level = 0
                # Get dirt manager and create dirt pile
                dirt_manager = self.task_data.get('dirt_manager')
                if dirt_manager:
                    # Create dirt pile near entrance
                    offset_x = random.uniform(-2, 2)
                    offset_y = random.uniform(-2, 2)
                    dirt_manager.create_dirt_from_dig(
                        entrance[0] + offset_x,
                        entrance[1] + offset_y,
                        level=0,
                        amount=worker.carrying_amount
                    )
                worker.drop()  # Clear carrying state
                self.internal_state = WorkerState.IDLE.value
                self.current_task = TaskType.NONE
                self.dirt_deposited = True
        else:
            # Already on surface - create dirt pile here
            dirt_manager = self.task_data.get('dirt_manager')
            if dirt_manager:
                dirt_manager.create_dirt_from_dig(
                    worker.x, worker.y,
                    level=0,
                    amount=worker.carrying_amount
                )
            worker.drop()
            self.internal_state = WorkerState.IDLE.value
            self.current_task = TaskType.NONE
    
    # ==================== SOLDIER BEHAVIOR ====================
    
    def _update_soldier(self, dt: float, world, pheromone_manager, room_manager,
                        ant_manager, enemy_manager) -> None:
        """
        Update soldier ant behavior.
        
        Soldier lifecycle:
        1. 30% of soldiers guard entrance on surface
        2. 70% wait in barracks or patrol inside
        3. When fear pheromone detected: move to source
        4. When enemy visible: attack
        5. If losing and few soldiers left: retreat and leave fear pheromone
        """
        soldier = self.ant
        
        # FIX: Ensure valid internal_state (0 is invalid!)
        if self.internal_state == 0:
            self.internal_state = SoldierState.IDLE.value
        
        # Check for fear pheromone (soldiers respond to it)
        fear = pheromone_manager.get_strongest_in_radius(
            int(soldier.x), int(soldier.y),
            radius=10, pheromone_type=PheromoneType.FEAR,
            level=soldier.level
        )
        
        if fear and fear.strength > 0.15:
            # Move towards fear source (to help)
            self.internal_state = SoldierState.RESPONDING_TO_ALARM.value
            self.current_task = TaskType.RESPOND_ALARM
            self.task_target = (fear.x, fear.y)
            soldier.state = AntState.MOVING
            return
        
        # Check for nearby enemies
        if enemy_manager:
            enemy = enemy_manager.get_nearest_enemy(soldier.x, soldier.y, max_radius=15)
            if enemy:
                self.internal_state = SoldierState.ATTACKING.value
                self.current_task = TaskType.ATTACK
                self.attack_target = enemy
                self.task_target = enemy.position
                soldier.state = AntState.ATTACKING
                
                # Leave fear pheromone to alert others
                pheromone_manager.leave_fear_trail(int(soldier.x), int(soldier.y), soldier.level)
                return
        
        # State machine for soldier behavior
        if self.internal_state == SoldierState.IDLE.value:
            self._soldier_assign_duty(ant_manager, room_manager)
        
        elif self.internal_state == SoldierState.GUARDING_ENTRANCE.value:
            self._soldier_guard_entrance(ant_manager, dt)
        
        elif self.internal_state == SoldierState.GUARDING_INSIDE.value:
            self._soldier_guard_inside(room_manager, dt)
        
        elif self.internal_state == SoldierState.PATROLLING.value:
            self._soldier_patrol(ant_manager, dt)
        
        elif self.internal_state == SoldierState.ATTACKING.value:
            self._soldier_attack(enemy_manager, pheromone_manager, ant_manager)
        
        elif self.internal_state == SoldierState.RETREATING.value:
            self._soldier_retreat(pheromone_manager, ant_manager)
    
    def _soldier_assign_duty(self, ant_manager, room_manager):
        """Assign soldier to guard duty."""
        soldier = self.ant
        
        # Determine if this soldier should be entrance guard (30% chance)
        if not hasattr(self, '_duty_assigned'):
            self.is_entrance_guard = random.random() < 0.3
            self._duty_assigned = True
        
        if self.is_entrance_guard:
            self.internal_state = SoldierState.GUARDING_ENTRANCE.value
            self.current_task = TaskType.GUARD_ENTRANCE
            # Go to surface
            soldier.level = 0
        else:
            # Check if barracks exists
            barracks = room_manager.get_rooms_by_type(
                __import__('rooms.room', fromlist=['RoomType']).RoomType.BARRACKS
            )
            if barracks:
                self.internal_state = SoldierState.GUARDING_INSIDE.value
                self.current_task = TaskType.GUARD_INSIDE
            else:
                self.internal_state = SoldierState.PATROLLING.value
                self.current_task = TaskType.PATROL
    
    def _soldier_guard_entrance(self, ant_manager, dt):
        """Guard the colony entrance on surface."""
        soldier = self.ant
        entrance = ant_manager.entrance_position
        
        # Stay near entrance
        if self.explore_timer <= 0:
            # Pick patrol point near entrance
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(1, 3)
            self.explore_target = (
                entrance[0] + math.cos(angle) * distance,
                entrance[1] + math.sin(angle) * distance
            )
            self.explore_timer = random.uniform(5.0, 10.0)
        else:
            self.explore_timer -= dt
        
        if self.explore_target:
            self.task_target = self.explore_target
            soldier.state = AntState.MOVING
    
    def _soldier_guard_inside(self, room_manager, dt):
        """Guard inside the colony (in barracks)."""
        soldier = self.ant
        
        # Get barracks
        from rooms.room import RoomType
        barracks_list = room_manager.get_rooms_by_type(RoomType.BARRACKS)
        
        if barracks_list:
            barracks = barracks_list[0]  # Use first barracks
            if not barracks.contains(int(soldier.x), int(soldier.y)):
                self.task_target = barracks.center
                soldier.state = AntState.MOVING
            else:
                # Patrol inside barracks
                if self.explore_timer <= 0:
                    self.explore_target = (
                        barracks.x + random.uniform(0, barracks.width),
                        barracks.y + random.uniform(0, barracks.height)
                    )
                    self.explore_timer = random.uniform(3.0, 8.0)
                else:
                    self.explore_timer -= dt
                
                if self.explore_target:
                    self.task_target = self.explore_target
                    soldier.state = AntState.MOVING
        else:
            # No barracks - patrol near queen
            self.internal_state = SoldierState.PATROLLING.value
    
    def _soldier_patrol(self, ant_manager, dt):
        """Patrol near colony entrance underground."""
        soldier = self.ant
        entrance = ant_manager.entrance_position
        
        if self.explore_timer <= 0:
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(3, 8)
            self.explore_target = (
                entrance[0] + math.cos(angle) * distance,
                entrance[1] + math.sin(angle) * distance
            )
            self.explore_timer = random.uniform(3.0, 8.0)
        else:
            self.explore_timer -= dt
        
        if self.explore_target:
            self.task_target = self.explore_target
            soldier.state = AntState.MOVING
    
    def _soldier_attack(self, enemy_manager, pheromone_manager, ant_manager):
        """Attack enemy."""
        soldier = self.ant
        
        if not self.attack_target or not hasattr(self.attack_target, 'is_alive'):
            self.internal_state = SoldierState.IDLE.value
            self.current_task = TaskType.NONE
            return
        
        if not self.attack_target.is_alive:
            self.internal_state = SoldierState.IDLE.value
            self.current_task = TaskType.NONE
            self.attack_target = None
            return
        
        # Move towards enemy
        self.task_target = self.attack_target.position
        soldier.state = AntState.ATTACKING
        
        # Check if in attack range
        dist = math.sqrt(
            (soldier.x - self.attack_target.position[0])**2 +
            (soldier.y - self.attack_target.position[1])**2
        )
        
        if dist <= soldier.attack_range:
            # Attack!
            if hasattr(soldier, 'attack'):
                soldier.attack(self.attack_target)
            
            # Leave fear pheromone
            pheromone_manager.leave_fear_trail(int(soldier.x), int(soldier.y), soldier.level)
        
        # Check if we should retreat
        alive_soldiers = sum(1 for a in ant_manager.ants 
                           if a.ant_type == AntType.SOLDIER and a.is_alive)
        if alive_soldiers <= 3 and soldier.health < soldier.max_health * 0.5:
            self.internal_state = SoldierState.RETREATING.value
            self.current_task = TaskType.RETREAT
    
    def _soldier_retreat(self, pheromone_manager, ant_manager):
        """Retreat when overwhelmed."""
        soldier = self.ant
        
        # Leave fear pheromone while retreating
        pheromone_manager.leave_fear_trail(int(soldier.x), int(soldier.y), soldier.level)
        
        # Run to entrance/colony
        entrance = ant_manager.entrance_position
        self.task_target = (float(entrance[0]), float(entrance[1]))
        soldier.state = AntState.FLEEING
        
        # If reached safety, go back to guarding
        dist = math.sqrt((soldier.x - entrance[0])**2 + (soldier.y - entrance[1])**2)
        if dist < 3:
            self.internal_state = SoldierState.IDLE.value
            self.current_task = TaskType.NONE
    
    # ==================== NURSE BEHAVIOR ====================
    
    def _update_nurse(self, dt: float, world, pheromone_manager,
                      room_manager, ant_manager) -> None:
        """
        Update nurse ant behavior.
        
        Nurse lifecycle:
        1. Check queen for eggs
        2. Pick up eggs and carry to nursery
        3. Feed larvae (get food from warehouse)
        4. Care for eggs/larvae in nursery
        """
        nurse = self.ant
        
        # FIX: Ensure valid internal_state (0 is invalid!)
        if self.internal_state == 0:
            self.internal_state = NurseState.IDLE.value
        
        # State machine for nurse behavior
        if self.internal_state == NurseState.IDLE.value:
            self._nurse_start_task(ant_manager, room_manager)
        
        elif self.internal_state == NurseState.GOING_TO_QUEEN.value:
            self._nurse_go_to_queen(ant_manager)
        
        elif self.internal_state == NurseState.PICKING_UP_EGG.value:
            self._nurse_pickup_egg(ant_manager)
        
        elif self.internal_state == NurseState.CARRYING_EGG.value:
            self._nurse_carry_egg(room_manager)
        
        elif self.internal_state == NurseState.GOING_TO_NURSERY.value:
            self._nurse_go_to_nursery(room_manager)
        
        elif self.internal_state == NurseState.CARING_FOR_LARVAE.value:
            self._nurse_care_larvae(room_manager, ant_manager)
        
        elif self.internal_state == NurseState.GETTING_FOOD.value:
            self._nurse_get_food(room_manager)
        
        elif self.internal_state == NurseState.FEEDING_LARVAE.value:
            self._nurse_feed_larvae()
    
    def _nurse_start_task(self, ant_manager, room_manager):
        """Start a new task for nurse."""
        nurse = self.ant
        
        # If carrying egg, take it to nursery
        if nurse.carrying_egg:
            self.internal_state = NurseState.CARRYING_EGG.value
            return
        
        # Check for hungry larvae
        for egg in nurse.cared_for:
            if egg.is_larva and egg.needs_food > 10:
                self.internal_state = NurseState.GETTING_FOOD.value
                return
        
        # Check for eggs at queen
        if ant_manager.queen and ant_manager.queen.ready_eggs:
            self.internal_state = NurseState.GOING_TO_QUEEN.value
            return
        
        # Check for interaction pheromone from queen (needs food/water)
        # This would be checked via pheromone_manager
        
        # Default: care for existing eggs/larvae
        if nurse.cared_for:
            self.internal_state = NurseState.CARING_FOR_LARVAE.value
        else:
            # Go to nursery and wait
            self.internal_state = NurseState.GOING_TO_NURSERY.value
    
    def _nurse_go_to_queen(self, ant_manager):
        """Go to queen to pick up eggs."""
        nurse = self.ant
        
        if not ant_manager.queen:
            self.internal_state = NurseState.IDLE.value
            return
        
        queen = ant_manager.queen
        self.task_target = queen.position
        nurse.state = AntState.MOVING
        
        # Check if at queen
        dist = math.sqrt((nurse.x - queen.x)**2 + (nurse.y - queen.y)**2)
        if dist < 2.0:
            self.internal_state = NurseState.PICKING_UP_EGG.value
    
    def _nurse_pickup_egg(self, ant_manager):
        """Pick up egg from queen."""
        nurse = self.ant
        
        if not ant_manager.queen or not ant_manager.queen.ready_eggs:
            self.internal_state = NurseState.IDLE.value
            return
        
        # Pick up egg
        egg = ant_manager.queen.give_egg()
        if egg:
            nurse.pick_up_egg(egg)
            self.internal_state = NurseState.CARRYING_EGG.value
        else:
            self.internal_state = NurseState.IDLE.value
    
    def _nurse_carry_egg(self, room_manager):
        """Carry egg to nursery."""
        nurse = self.ant
        
        if not nurse.carrying_egg:
            self.internal_state = NurseState.IDLE.value
            return
        
        # Find nursery
        nursery = room_manager.get_nursery(nurse.level)
        if not nursery:
            # No nursery - drop egg
            nurse.drop_egg()
            self.internal_state = NurseState.IDLE.value
            return
        
        self.task_target = nursery.center
        nurse.state = AntState.CARRYING
        
        # Check if at nursery
        if nursery.contains(int(nurse.x), int(nurse.y)):
            # Drop egg in nursery
            egg = nurse.drop_egg()
            if egg:
                nurse.care_for(egg)
            self.internal_state = NurseState.CARING_FOR_LARVAE.value
    
    def _nurse_go_to_nursery(self, room_manager):
        """Go to nursery room."""
        nurse = self.ant
        
        nursery = room_manager.get_nursery(nurse.level)
        if not nursery:
            self.internal_state = NurseState.IDLE.value
            return
        
        self.task_target = nursery.center
        nurse.state = AntState.MOVING
        
        if nursery.contains(int(nurse.x), int(nurse.y)):
            self.internal_state = NurseState.CARING_FOR_LARVAE.value
    
    def _nurse_care_larvae(self, room_manager, ant_manager):
        """Care for eggs and larvae."""
        nurse = self.ant
        
        # Update all cared-for eggs
        for egg in nurse.cared_for:
            egg.update(0.1)
        
        # Check for hatching
        hatched = [egg for egg in nurse.cared_for if egg.hatch()]
        for egg in hatched:
            nurse.cared_for.remove(egg)
            # Spawn new ant
            ant_manager.spawn_ant_from_egg(egg)
        
        # Check for hungry larvae
        for egg in nurse.cared_for:
            if egg.is_larva and egg.needs_food > 10:
                self.internal_state = NurseState.GETTING_FOOD.value
                return
        
        # Stay in caring state
        nurse.state = AntState.CARING
    
    def _nurse_get_food(self, room_manager):
        """Get food from warehouse for larvae."""
        nurse = self.ant
        
        # If already carrying food, go feed larvae
        if nurse.is_carrying and nurse.carrying == 'food':
            self.internal_state = NurseState.FEEDING_LARVAE.value
            return
        
        # Find warehouse with food
        warehouse = room_manager.get_warehouse_with_resource('food', nurse.level)
        if not warehouse:
            self.internal_state = NurseState.CARING_FOR_LARVAE.value
            return
        
        self.task_target = warehouse.center
        nurse.state = AntState.MOVING
        
        # Check if at warehouse
        if warehouse.contains(int(nurse.x), int(nurse.y)):
            food = warehouse.remove_resource('food', 5)
            if food > 0:
                nurse.pick_up('food', food)
            self.internal_state = NurseState.FEEDING_LARVAE.value
    
    def _nurse_feed_larvae(self):
        """Feed hungry larvae."""
        nurse = self.ant
        
        if not nurse.is_carrying or nurse.carrying != 'food':
            self.internal_state = NurseState.CARING_FOR_LARVAE.value
            return
        
        # Find hungry larva
        for egg in nurse.cared_for:
            if egg.is_larva and egg.needs_food > 0:
                fed = nurse.feed_larva(egg, nurse.carrying_amount)
                if fed > 0:
                    nurse.carrying_amount -= int(fed)
                    if nurse.carrying_amount <= 0:
                        nurse.drop()
                        break
        
        self.internal_state = NurseState.CARING_FOR_LARVAE.value
    
    # ==================== QUEEN BEHAVIOR ====================
    
    def _update_queen(self, dt: float, ant_manager, pheromone_manager, room_manager) -> None:
        """
        Update queen ant behavior.
        
        Queen lifecycle:
        1. Stay in chamber (minimal movement)
        2. Lay eggs periodically (requires food and water)
        3. If hungry/thirsty: emit interaction pheromone to attract workers/nurses
        """
        queen = self.ant
        
        # Queen doesn't move much - stay in chamber
        if queen.chamber_position:
            # Occasionally move slightly within chamber
            if random.random() < 0.01:
                offset_x = random.uniform(-1, 1)
                offset_y = random.uniform(-1, 1)
                queen.x = queen.chamber_position[0] + offset_x
                queen.y = queen.chamber_position[1] + offset_y
        
        # Check if queen needs food or water
        if queen.hunger > 50 or queen.thirst > 50:
            # Emit interaction pheromone to attract workers
            pheromone_manager.leave_interaction_trail(
                int(queen.x), int(queen.y), queen.level
            )
            
            # Try to get food from nearby warehouse
            warehouse = room_manager.get_warehouse_with_resource('food', queen.level)
            if warehouse and warehouse.contains(int(queen.x), int(queen.y)):
                if queen.hunger > 50:
                    food = warehouse.remove_resource('food', min(20, queen.hunger))
                    queen.eat(food)
                
                if queen.thirst > 50:
                    water = warehouse.remove_resource('water', min(20, queen.thirst))
                    queen.drink(water)
        
        # Try to lay eggs
        if queen.can_lay_egg():
            queen.try_lay_egg()
            queen.state = AntState.LAYING
        else:
            queen.state = AntState.IDLE
    
    # ==================== UTILITY METHODS ====================
    
    def move_towards_target(self, dt: float) -> bool:
        """Move ant towards current target."""
        if not self.task_target:
            return True
        
        return self.ant.move_towards(
            self.task_target[0], self.task_target[1], dt
        )
    
    def assign_dig_task(self, x: int, y: int) -> None:
        """Assign a digging task."""
        self.current_task = TaskType.DIG
        self.dig_target = (x, y)
        self.task_target = (float(x), float(y))
        self.internal_state = WorkerState.DIGGING.value
    
    def assign_gather_task(self, x: int, y: int) -> None:
        """Assign a gathering task (forage for food/water)."""
        self.current_task = TaskType.FORAGE
        self.task_target = (float(x), float(y))
        self.internal_state = WorkerState.SEARCHING_FOOD.value
    
    def assign_scout_task(self, x: int, y: int) -> None:
        """Assign a scouting task (explore area)."""
        self.current_task = TaskType.FORAGE
        self.task_target = (float(x), float(y))
        self.internal_state = WorkerState.SEARCHING_FOOD.value
    
    def assign_build_task(self, x: int, y: int, tile_type) -> None:
        """Assign a building task."""
        self.current_task = TaskType.BUILD
        self.task_target = (float(x), float(y))
        self.task_data['tile_type'] = tile_type
    
    def get_status_string(self) -> str:
        """Get human-readable status string for UI."""
        task_names = {
            TaskType.NONE: "Бездействует",
            TaskType.FORAGE: "Ищет еду",
            TaskType.RETURN_WITH_FOOD: "Несёт еду",
            TaskType.DIG: "Роет",
            TaskType.BUILD: "Строит",
            TaskType.CARRY_FOOD: "Несёт еду",
            TaskType.CARRY_WATER: "Несёт воду",
            TaskType.CARRY_DIRT: "Несёт землю",
            TaskType.FEED_QUEEN: "Кормит матку",
            TaskType.WATER_QUEEN: "Поит матку",
            TaskType.GO_TO_SURFACE: "Идёт на поверхность",
            TaskType.GO_UNDERGROUND: "Идёт под землю",
            TaskType.GUARD_ENTRANCE: "Охраняет вход",
            TaskType.GUARD_INSIDE: "Охраняет внутри",
            TaskType.PATROL: "Патрулирует",
            TaskType.ATTACK: "Атакует",
            TaskType.RESPOND_ALARM: "Responds to alarm",
            TaskType.RETREAT: "Отступает",
            TaskType.CARE_EGGS: "Ухаживает за яйцами",
            TaskType.FEED_LARVAE: "Кормит личинок",
            TaskType.MOVE_EGGS: "Переносит яйца",
            TaskType.CHECK_QUEEN: "Проверяет матку",
            TaskType.GET_FOOD_FOR_LARVAE: " Берёт еду для личинок",
        }
        return task_names.get(self.current_task, "Неизвестно")
