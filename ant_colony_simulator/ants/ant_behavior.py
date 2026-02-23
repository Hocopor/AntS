"""
Ant Behavior Module - AI behavior system for ants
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
from core.config import get_config


class TaskType(Enum):
    """Types of tasks ants can perform."""
    NONE = auto()
    # Worker tasks
    FORAGE = auto()
    DIG = auto()
    BUILD = auto()
    CARRY_FOOD = auto()
    CARRY_WATER = auto()
    CARRY_DIRT = auto()
    FEED_QUEEN = auto()
    WATER_QUEEN = auto()
    # Soldier tasks
    GUARD = auto()
    PATROL = auto()
    ATTACK = auto()
    RESPOND_ALARM = auto()
    # Nurse tasks
    CARE_EGGS = auto()
    FEED_LARVAE = auto()
    MOVE_EGGS = auto()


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
    
    # Exploration
    explore_target: Optional[Tuple[float, float]] = None
    explore_timer: float = 0.0
    
    # Digging
    dig_target: Optional[Tuple[int, int]] = None
    
    # Combat
    attack_target: Optional[Any] = None
    flee_timer: float = 0.0
    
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
        
        # Check critical needs first
        if self._check_critical_needs(world, room_manager):
            return
        
        # Check for fear pheromone (except soldiers who respond to it)
        if self.ant.ant_type != AntType.SOLDIER:
            if self._check_fear_pheromone(pheromone_manager):
                return
        
        # Type-specific behavior
        if self.ant.ant_type == AntType.WORKER:
            self._update_worker(dt, world, pheromone_manager, room_manager, ant_manager)
        elif self.ant.ant_type == AntType.SOLDIER:
            self._update_soldier(dt, world, pheromone_manager, ant_manager, enemy_manager)
        elif self.ant.ant_type == AntType.NURSE:
            self._update_nurse(dt, world, pheromone_manager, room_manager, ant_manager)
        elif self.ant.ant_type == AntType.QUEEN:
            self._update_queen(dt, ant_manager)
    
    def _check_critical_needs(self, world, room_manager) -> bool:
        """Check and handle critical hunger/thirst."""
        config = get_config().ant
        
        if self.ant.hunger >= config.critical_hunger or self.ant.thirst >= config.critical_thirst:
            # Find warehouse with food/water
            if self.ant.hunger >= config.critical_hunger:
                warehouse = room_manager.get_warehouse_with_resource('food', self.ant.level)
                if warehouse:
                    self.current_task = TaskType.CARRY_FOOD
                    self.task_target = warehouse.center
                    self.task_data['need'] = 'food'
                    return True
            
            if self.ant.thirst >= config.critical_thirst:
                warehouse = room_manager.get_warehouse_with_resource('water', self.ant.level)
                if warehouse:
                    self.current_task = TaskType.CARRY_WATER
                    self.task_target = warehouse.center
                    self.task_data['need'] = 'water'
                    return True
        
        return False
    
    def _check_fear_pheromone(self, pheromone_manager) -> bool:
        """Check for fear pheromone and flee if detected."""
        fear = pheromone_manager.get_strongest_in_radius(
            int(self.ant.x), int(self.ant.y),
            radius=3, pheromone_type=PheromoneType.FEAR,
            level=self.ant.level
        )
        
        if fear and fear.strength > 0.1:
            # Flee towards colony
            self.ant.state = AntState.FLEEING
            self.current_task = TaskType.NONE
            # Get gradient away from fear
            dx = self.ant.x - fear.x
            dy = self.ant.y - fear.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 0:
                self.task_target = (self.ant.x + dx/dist * 10, self.ant.y + dy/dist * 10)
            return True
        
        return False
    
    def _update_worker(self, dt: float, world, pheromone_manager, 
                       room_manager, ant_manager) -> None:
        """Update worker ant behavior."""
        worker = self.ant
        
        # If carrying something, bring it to storage
        if worker.is_carrying:
            self._carry_to_storage(worker, room_manager, pheromone_manager)
            return
        
        # Check for food pheromone
        food_pheromone = pheromone_manager.get_strongest_in_radius(
            int(worker.x), int(worker.y),
            radius=5, pheromone_type=PheromoneType.FOOD,
            level=worker.level
        )
        
        if food_pheromone and food_pheromone.strength > 0.1:
            # Follow food pheromone
            gradient = pheromone_manager.get_gradient(
                int(worker.x), int(worker.y),
                PheromoneType.FOOD, worker.level
            )
            if gradient != (0.0, 0.0):
                self.task_target = (worker.x + gradient[0] * 5, worker.y + gradient[1] * 5)
                self.current_task = TaskType.FORAGE
                worker.state = AntState.MOVING
        
        # Check for building tasks
        if self.current_task == TaskType.DIG:
            self._execute_dig(worker, world, pheromone_manager)
            return
        
        if self.current_task == TaskType.BUILD:
            self._execute_build(worker, world)
            return
        
        # Default: forage for food
        if self.current_task == TaskType.NONE:
            self._start_forage(worker, world, pheromone_manager)
    
    def _update_soldier(self, dt: float, world, pheromone_manager,
                        ant_manager, enemy_manager) -> None:
        """Update soldier ant behavior."""
        soldier = self.ant
        
        # Check for fear pheromone (soldiers respond to it)
        fear = pheromone_manager.get_strongest_in_radius(
            int(soldier.x), int(soldier.y),
            radius=5, pheromone_type=PheromoneType.FEAR,
            level=soldier.level
        )
        
        if fear and fear.strength > 0.1:
            # Move towards fear source
            self.current_task = TaskType.RESPOND_ALARM
            self.task_target = (fear.x, fear.y)
            soldier.state = AntState.MOVING
            return
        
        # Check for nearby enemies
        if enemy_manager:
            enemy = enemy_manager.get_nearest_enemy(soldier.x, soldier.y, max_radius=10)
            if enemy:
                self.current_task = TaskType.ATTACK
                self.attack_target = enemy
                self.task_target = enemy.position
                soldier.state = AntState.ATTACKING
                return
        
        # Guard duty
        if soldier.guard_position:
            self.current_task = TaskType.GUARD
            self.task_target = soldier.guard_position
            
            # Check if at guard position
            if soldier.is_on_guard():
                # Patrol around guard position
                self._patrol_around_guard(soldier, dt)
            else:
                # Move to guard position
                soldier.state = AntState.MOVING
        else:
            # Default patrol near entrance
            self.current_task = TaskType.PATROL
            self._patrol(soldier, dt, ant_manager)
    
    def _update_nurse(self, dt: float, world, pheromone_manager,
                      room_manager, ant_manager) -> None:
        """Update nurse ant behavior."""
        nurse = self.ant
        
        # If carrying egg, bring to nursery
        if nurse.carrying_egg:
            nursery = room_manager.get_nursery(nurse.level)
            if nursery:
                self.task_target = nursery.center
                nurse.state = AntState.CARRYING
                
                # Check if at nursery
                if nursery.contains(int(nurse.x), int(nurse.y)):
                    nurse.cared_for.append(nurse.carrying_egg)
                    nurse.carrying_egg = None
                    nurse.state = AntState.CARING
            return
        
        # Check for eggs at queen
        if ant_manager.queen and ant_manager.queen.ready_eggs:
            queen_chamber = room_manager.get_queen_chamber(nurse.level)
            if queen_chamber and queen_chamber.contains(int(nurse.x), int(nurse.y)):
                # Pick up egg from queen
                egg = ant_manager.queen.give_egg()
                if egg:
                    nurse.pick_up_egg(egg)
                    self.current_task = TaskType.MOVE_EGGS
            else:
                # Move to queen
                self.task_target = ant_manager.queen.position
                nurse.state = AntState.MOVING
            return
        
        # Feed larvae
        hungry_larva = None
        for egg in nurse.cared_for:
            if egg.is_larva and egg.needs_food > 10:
                hungry_larva = egg
                break
        
        if hungry_larva:
            # Get food from warehouse
            warehouse = room_manager.get_warehouse_with_resource('food', nurse.level)
            if warehouse and not nurse.is_carrying:
                self.task_target = warehouse.center
                nurse.state = AntState.MOVING
                
                if warehouse.contains(int(nurse.x), int(nurse.y)):
                    food = warehouse.remove_resource('food', 5)
                    if food > 0:
                        nurse.pick_up('food', food)
            elif nurse.is_carrying and nurse.carrying == 'food':
                # Feed larva
                nurse.feed_larva(hungry_larva, nurse.carrying_amount)
                nurse.drop()
            return
        
        # Default: care for eggs
        self.current_task = TaskType.CARE_EGGS
        nurse.state = AntState.CARING
    
    def _update_queen(self, dt: float, ant_manager) -> None:
        """Update queen ant behavior."""
        queen = self.ant
        
        # Queen stays in chamber and lays eggs
        if queen.can_lay_egg():
            queen.try_lay_egg()
    
    def _carry_to_storage(self, worker: WorkerAnt, room_manager, pheromone_manager) -> None:
        """Carry resource to storage."""
        if not worker.is_carrying:
            return
        
        # Find warehouse
        warehouse = room_manager.get_warehouse_with_space(worker.level)
        if not warehouse:
            # No warehouse, drop resource
            worker.drop()
            return
        
        self.task_target = warehouse.center
        worker.state = AntState.CARRYING
        
        # Check if at warehouse
        if warehouse.contains(int(worker.x), int(worker.y)):
            # Store resource
            resource, amount = worker.drop()
            if resource and amount > 0:
                warehouse.add_resource(resource, amount)
            
            # Leave food pheromone trail
            pheromone_manager.leave_food_trail(
                int(worker.x), int(worker.y), worker.level
            )
            
            self.current_task = TaskType.NONE
    
    def _execute_dig(self, worker: WorkerAnt, world, pheromone_manager) -> None:
        """Execute digging task."""
        if not self.dig_target:
            self.current_task = TaskType.NONE
            return
        
        tx, ty = self.dig_target
        
        # Check if at dig site
        if int(worker.x) == tx and int(worker.y) == ty:
            tile = world.get_tile(tx, ty, worker.level)
            if tile and tile.is_diggable:
                success, dirt_amount = world.dig_tile(tx, ty, worker.level, worker.dig_power)
                if success:
                    # Create dirt to carry
                    worker.pick_up('dirt', dirt_amount)
                    self.current_task = TaskType.CARRY_DIRT
                    self.dig_target = None
                    
                    # Leave home pheromone
                    pheromone_manager.leave_home_trail(tx, ty, worker.level)
        else:
            # Move to dig site
            self.task_target = (float(tx), float(ty))
            worker.state = AntState.MOVING
    
    def _execute_build(self, worker: WorkerAnt, world) -> None:
        """Execute building task."""
        if not self.task_target:
            self.current_task = TaskType.NONE
            return
        
        tx, ty = int(self.task_target[0]), int(self.task_target[1])
        
        # Check if at build site
        if int(worker.x) == tx and int(worker.y) == ty:
            # Place tile
            from world.tile import Tile, TileType
            tile_type = self.task_data.get('tile_type', TileType.TUNNEL)
            world.set_tile(tx, ty, Tile(type=tile_type, level=worker.level))
            self.current_task = TaskType.NONE
        else:
            worker.state = AntState.MOVING
    
    def _start_forage(self, worker: WorkerAnt, world, pheromone_manager) -> None:
        """Start foraging for food."""
        # Leave home trail while exploring
        pheromone_manager.leave_home_trail(
            int(worker.x), int(worker.y), worker.level
        )
        
        # Random exploration
        if self.explore_timer <= 0 or self.explore_target is None:
            # Pick new exploration target
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(5, 15)
            self.explore_target = (
                worker.x + math.cos(angle) * distance,
                worker.y + math.sin(angle) * distance
            )
            self.explore_timer = random.uniform(2.0, 5.0)
        else:
            self.explore_timer -= 0.1
        
        # Check for food at current position
        tile = world.get_tile(int(worker.x), int(worker.y), worker.level)
        if tile and tile.has_resource:
            resource_type, amount = world.harvest_resource(
                int(worker.x), int(worker.y), worker.level, 
                min(5, worker.carry_capacity - worker.carrying_amount)
            )
            if amount > 0:
                worker.pick_up(resource_type, amount)
                self.current_task = TaskType.CARRY_FOOD if resource_type == 'food' else TaskType.CARRY_WATER
                
                # Convert home trail to food trail
                pheromone_manager.leave_food_trail(
                    int(worker.x), int(worker.y), worker.level
                )
                return
        
        # Move towards exploration target
        self.task_target = self.explore_target
        worker.state = AntState.MOVING
        self.current_task = TaskType.FORAGE
    
    def _patrol_around_guard(self, soldier: SoldierAnt, dt: float) -> None:
        """Patrol around guard position."""
        if self.explore_timer <= 0:
            # Pick new patrol point
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(1, soldier.patrol_radius)
            if soldier.guard_position:
                self.explore_target = (
                    soldier.guard_position[0] + math.cos(angle) * distance,
                    soldier.guard_position[1] + math.sin(angle) * distance
                )
            self.explore_timer = random.uniform(3.0, 8.0)
        else:
            self.explore_timer -= dt
        
        if self.explore_target:
            self.task_target = self.explore_target
            soldier.state = AntState.MOVING
    
    def _patrol(self, soldier: SoldierAnt, dt: float, ant_manager) -> None:
        """Patrol near colony entrance."""
        if ant_manager.entrance_position:
            entrance = ant_manager.entrance_position
            
            if self.explore_timer <= 0:
                angle = random.uniform(0, 2 * math.pi)
                distance = random.uniform(3, soldier.patrol_radius)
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
    
    def assign_build_task(self, x: int, y: int, tile_type) -> None:
        """Assign a building task."""
        self.current_task = TaskType.BUILD
        self.task_target = (float(x), float(y))
        self.task_data['tile_type'] = tile_type
    
    def assign_gather_task(self, x: int, y: int) -> None:
        """Assign a gathering task."""
        self.current_task = TaskType.FORAGE
        self.task_target = (float(x), float(y))
    
    def clear_task(self) -> None:
        """Clear current task."""
        self.current_task = TaskType.NONE
        self.task_target = None
        self.task_data.clear()
        self.dig_target = None
        self.attack_target = None
