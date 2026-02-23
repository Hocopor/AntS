"""
Ant Manager Module - Manages all ants in the colony
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import random
import math

from ants.ant import Ant, AntType, AntState
from ants.worker_ant import WorkerAnt
from ants.soldier_ant import SoldierAnt
from ants.nurse_ant import NurseAnt, Egg
from ants.queen_ant import QueenAnt
from ants.ant_behavior import AntBehavior, TaskType
from core.config import get_config


# Spatial hash cell size for optimization
SPATIAL_CELL_SIZE = 10


@dataclass
class AntManager:
    """
    Manages all ants in the colony.
    
    Handles:
    - Ant creation and removal
    - Ant updates each frame
    - Task assignment
    - Population control
    - Behavior management
    
    Attributes:
        ants: List of all ants
        behaviors: Dictionary mapping ant IDs to behaviors
        queen: The colony's queen
        max_population: Maximum ants allowed
        entrance_position: Colony entrance coordinates
        spatial_hash: Spatial hash for efficient proximity queries
    """
    
    ants: List[Ant] = field(default_factory=list)
    behaviors: Dict[int, AntBehavior] = field(default_factory=dict)
    queen: Optional[QueenAnt] = None
    max_population: int = 1000
    entrance_position: Tuple[int, int] = (0, 0)
    
    # Counters for each type
    worker_count: int = 0
    soldier_count: int = 0
    nurse_count: int = 0
    
    # Spatial hash for optimization
    spatial_hash: Dict[Tuple[int, int], List[Ant]] = field(default_factory=dict)
    _spatial_hash_dirty: bool = True
    
    def _rebuild_spatial_hash(self) -> None:
        """Rebuild spatial hash for efficient queries."""
        self.spatial_hash.clear()
        for ant in self.ants:
            if not ant.is_alive:
                continue
            cell_x = int(ant.x // SPATIAL_CELL_SIZE)
            cell_y = int(ant.y // SPATIAL_CELL_SIZE)
            cell = (cell_x, cell_y)
            if cell not in self.spatial_hash:
                self.spatial_hash[cell] = []
            self.spatial_hash[cell].append(ant)
        self._spatial_hash_dirty = False
    
    def _update_ant_in_spatial_hash(self, ant: Ant, old_x: float, old_y: float) -> None:
        """Update ant position in spatial hash."""
        if self._spatial_hash_dirty:
            return
            
        old_cell = (int(old_x // SPATIAL_CELL_SIZE), int(old_y // SPATIAL_CELL_SIZE))
        new_cell = (int(ant.x // SPATIAL_CELL_SIZE), int(ant.y // SPATIAL_CELL_SIZE))
        
        if old_cell != new_cell:
            # Remove from old cell
            if old_cell in self.spatial_hash and ant in self.spatial_hash[old_cell]:
                self.spatial_hash[old_cell].remove(ant)
            # Add to new cell
            if new_cell not in self.spatial_hash:
                self.spatial_hash[new_cell] = []
            self.spatial_hash[new_cell].append(ant)
    
    def initialize_colony(self, queen_x: float, queen_y: float,
                         num_workers: int = 5,
                         num_soldiers: int = 2,
                         num_nurses: int = 2) -> None:
        """
        Initialize a new colony with starting ants.
        
        Args:
            queen_x: Queen's X position
            queen_y: Queen's Y position
            num_workers: Starting worker count
            num_soldiers: Starting soldier count
            num_nurses: Starting nurse count
        """
        config = get_config().ant
        
        # Create queen
        self.queen = QueenAnt(
            x=queen_x, y=queen_y, level=1,
            egg_lay_rate=config.queen_egg_lay_rate,
            max_eggs_at_once=config.queen_max_eggs_at_once
        )
        self.queen.set_chamber(queen_x, queen_y)
        self.add_ant(self.queen)
        
        # Set entrance position
        self.entrance_position = (int(queen_x), int(queen_y))
        
        # Create workers
        for i in range(num_workers):
            worker = WorkerAnt(
                x=queen_x + random.uniform(-2, 2),
                y=queen_y + random.uniform(-2, 2),
                level=1,
                speed=config.worker_speed,
                health=config.worker_health,
                max_health=config.worker_health,
                dig_power=config.worker_dig_power,
                carry_capacity=config.worker_carry_capacity
            )
            self.add_ant(worker)
            
        # Create soldiers
        for i in range(num_soldiers):
            soldier = SoldierAnt(
                x=queen_x + random.uniform(-2, 2),
                y=queen_y + random.uniform(-2, 2),
                level=1,
                speed=config.soldier_speed,
                health=config.soldier_health,
                max_health=config.soldier_health,
                attack_power=config.soldier_attack_power,
                attack_range=config.soldier_attack_range
            )
            # Set guard position near entrance
            soldier.set_guard_position(queen_x, queen_y - 3)
            self.add_ant(soldier)
            
        # Create nurses
        for i in range(num_nurses):
            nurse = NurseAnt(
                x=queen_x + random.uniform(-2, 2),
                y=queen_y + random.uniform(-2, 2),
                level=1,
                speed=config.nurse_speed,
                health=config.nurse_health,
                max_health=config.nurse_health,
                max_care_count=config.nurse_max_care_count
            )
            self.add_ant(nurse)
            
    def add_ant(self, ant: Ant) -> bool:
        """
        Add an ant to the colony.
        
        Args:
            ant: Ant to add
            
        Returns:
            True if added, False if at max population
        """
        if len(self.ants) >= self.max_population:
            return False
            
        self.ants.append(ant)
        
        # Create behavior for this ant
        behavior = AntBehavior(ant=ant)
        self.behaviors[ant._id] = behavior
        
        # Update counters
        if ant.ant_type == AntType.WORKER:
            self.worker_count += 1
        elif ant.ant_type == AntType.SOLDIER:
            self.soldier_count += 1
        elif ant.ant_type == AntType.NURSE:
            self.nurse_count += 1
        
        # Mark spatial hash as dirty
        self._spatial_hash_dirty = True
            
        return True
        
    def remove_ant(self, ant: Ant) -> None:
        """
        Remove an ant from the colony.
        
        Args:
            ant: Ant to remove
        """
        if ant in self.ants:
            self.ants.remove(ant)
            
            # Remove behavior
            if ant._id in self.behaviors:
                del self.behaviors[ant._id]
            
            # Update counters
            if ant.ant_type == AntType.WORKER:
                self.worker_count -= 1
            elif ant.ant_type == AntType.SOLDIER:
                self.soldier_count -= 1
            elif ant.ant_type == AntType.NURSE:
                self.nurse_count -= 1
            
            # Mark spatial hash as dirty
            self._spatial_hash_dirty = True
                
    def spawn_ant_from_egg(self, egg: Egg, ant_type: AntType = AntType.WORKER) -> Optional[Ant]:
        """
        Spawn a new ant from a hatched egg.
        
        Args:
            egg: The hatched egg
            ant_type: Type of ant to spawn
            
        Returns:
            The new ant or None if at max population
        """
        if len(self.ants) >= self.max_population:
            return None
            
        config = get_config().ant
        
        # Determine ant type based on colony needs
        if ant_type == AntType.WORKER:
            ant = WorkerAnt(
                x=egg.x, y=egg.y, level=1,
                speed=config.worker_speed,
                health=config.worker_health,
                max_health=config.worker_health
            )
        elif ant_type == AntType.SOLDIER:
            ant = SoldierAnt(
                x=egg.x, y=egg.y, level=1,
                speed=config.soldier_speed,
                health=config.soldier_health,
                max_health=config.soldier_health
            )
        elif ant_type == AntType.NURSE:
            ant = NurseAnt(
                x=egg.x, y=egg.y, level=1,
                speed=config.nurse_speed,
                health=config.nurse_health,
                max_health=config.nurse_health
            )
        else:
            ant = WorkerAnt(x=egg.x, y=egg.y, level=1)
            
        self.add_ant(ant)
        return ant
        
    def update(self, dt: float, world=None, pheromone_manager=None,
               room_manager=None, enemy_manager=None) -> None:
        """
        Update all ants.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            pheromone_manager: Pheromone manager instance
            room_manager: Room manager instance
            enemy_manager: Enemy manager instance
        """
        config = get_config().ant
        
        # Update all ants
        dead_ants = []
        for ant in self.ants:
            # Basic ant update (hunger, thirst, age)
            ant.hunger = min(100, ant.hunger + config.hunger_rate * dt)
            ant.thirst = min(100, ant.thirst + config.thirst_rate * dt)
            
            # Check for damage from starvation/dehydration
            if ant.hunger >= config.critical_hunger:
                ant.health -= config.health_damage_starving
            if ant.thirst >= config.critical_thirst:
                ant.health -= config.health_damage_dehydrated
            
            # Age the ant
            ant.age += 1
            
            # Check death
            if ant.health <= 0:
                ant.die()
                dead_ants.append(ant)
                continue
            
            # Update behavior
            if ant._id in self.behaviors:
                behavior = self.behaviors[ant._id]
                
                # Move towards target
                if behavior.task_target:
                    reached = behavior.move_towards_target(dt)
                    if reached and behavior.current_task == TaskType.ATTACK:
                        # Execute attack
                        if behavior.attack_target and hasattr(behavior.attack_target, 'is_alive'):
                            if behavior.attack_target.is_alive:
                                if hasattr(ant, 'attack'):
                                    ant.attack(behavior.attack_target)
                
                # Update AI behavior
                if world and pheromone_manager and room_manager:
                    behavior.update(dt, world, pheromone_manager, 
                                   room_manager, self, enemy_manager)
            
            # Type-specific updates
            if ant.ant_type == AntType.QUEEN:
                self._update_queen(ant, dt)
            elif ant.ant_type == AntType.NURSE:
                self._update_nurse(ant, dt)
                
        # Remove dead ants
        for ant in dead_ants:
            self.remove_ant(ant)
            
    def _update_queen(self, queen: QueenAnt, dt: float) -> None:
        """Update queen-specific logic."""
        # Queen lays eggs automatically
        if queen.can_lay_egg():
            queen.try_lay_egg()
    
    def _update_nurse(self, nurse: NurseAnt, dt: float) -> None:
        """Update nurse-specific logic."""
        # Update cared-for eggs
        for egg in nurse.cared_for:
            egg.update(dt)
            
        # Check for hatching
        hatched = [egg for egg in nurse.cared_for if egg.hatch()]
        for egg in hatched:
            nurse.cared_for.remove(egg)
            # Spawn new ant
            self.spawn_ant_from_egg(egg)
        
    def get_ants_in_radius(self, x: float, y: float, 
                           radius: float, level: int = None) -> List[Ant]:
        """
        Get all ants within a radius using spatial hash optimization.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            radius: Search radius
            level: Optional level filter
            
        Returns:
            List of ants in radius
        """
        # Rebuild spatial hash if dirty
        if self._spatial_hash_dirty:
            self._rebuild_spatial_hash()
        
        result = []
        cell_radius = int(radius // SPATIAL_CELL_SIZE) + 1
        center_cell_x = int(x // SPATIAL_CELL_SIZE)
        center_cell_y = int(y // SPATIAL_CELL_SIZE)
        
        # Check only relevant cells
        for dx in range(-cell_radius, cell_radius + 1):
            for dy in range(-cell_radius, cell_radius + 1):
                cell = (center_cell_x + dx, center_cell_y + dy)
                if cell not in self.spatial_hash:
                    continue
                    
                for ant in self.spatial_hash[cell]:
                    if level is not None and ant.level != level:
                        continue
                    dist_x = ant.x - x
                    dist_y = ant.y - y
                    if dist_x * dist_x + dist_y * dist_y <= radius * radius:
                        result.append(ant)
        
        return result
        
    def get_idle_workers(self) -> List[WorkerAnt]:
        """Get all idle workers."""
        return [a for a in self.ants 
                if a.ant_type == AntType.WORKER and a.state == AntState.IDLE]
        
    def get_idle_soldiers(self) -> List[SoldierAnt]:
        """Get all idle soldiers."""
        return [a for a in self.ants 
                if a.ant_type == AntType.SOLDIER and a.state == AntState.IDLE]
        
    def get_idle_nurses(self) -> List[NurseAnt]:
        """Get all idle nurses."""
        return [a for a in self.ants 
                if a.ant_type == AntType.NURSE and a.state == AntState.IDLE]
        
    def assign_dig_task(self, x: float, y: float, 
                        num_workers: int = 1) -> List[WorkerAnt]:
        """
        Assign workers to dig at a location.
        
        Args:
            x: Target X coordinate
            y: Target Y coordinate
            num_workers: Number of workers to assign
            
        Returns:
            List of assigned workers
        """
        assigned = []
        
        for ant in self.ants:
            if ant.ant_type != AntType.WORKER:
                continue
            if len(assigned) >= num_workers:
                break
                
            if ant._id in self.behaviors:
                behavior = self.behaviors[ant._id]
                behavior.assign_dig_task(int(x), int(y))
                assigned.append(ant)
            
        return assigned
        
    def assign_gather_task(self, x: float, y: float,
                          num_workers: int = 1) -> List[WorkerAnt]:
        """
        Assign workers to gather at a location.
        
        Args:
            x: Target X coordinate
            y: Target Y coordinate
            num_workers: Number of workers to assign
            
        Returns:
            List of assigned workers
        """
        assigned = []
        
        for ant in self.ants:
            if ant.ant_type != AntType.WORKER:
                continue
            if len(assigned) >= num_workers:
                break
                
            if ant._id in self.behaviors:
                behavior = self.behaviors[ant._id]
                behavior.current_task = TaskType.FORAGE
                behavior.task_target = (x, y)
                assigned.append(ant)
            
        return assigned
    
    def assign_guard_task(self, x: float, y: float,
                         num_soldiers: int = 1) -> List[SoldierAnt]:
        """
        Assign soldiers to guard a location.
        
        Args:
            x: Target X coordinate
            y: Target Y coordinate
            num_soldiers: Number of soldiers to assign
            
        Returns:
            List of assigned soldiers
        """
        assigned = []
        
        for ant in self.ants:
            if ant.ant_type != AntType.SOLDIER:
                continue
            if len(assigned) >= num_soldiers:
                break
                
            ant.set_guard_position(x, y)
            if ant._id in self.behaviors:
                behavior = self.behaviors[ant._id]
                behavior.current_task = TaskType.GUARD
                behavior.task_target = (x, y)
            assigned.append(ant)
            
        return assigned
        
    @property
    def population(self) -> int:
        """Get current population."""
        return len(self.ants)
    
    @property
    def population_by_type(self) -> Dict[AntType, int]:
        """Get population breakdown by type."""
        return {
            AntType.WORKER: self.worker_count,
            AntType.SOLDIER: self.soldier_count,
            AntType.NURSE: self.nurse_count,
            AntType.QUEEN: 1 if self.queen else 0
        }
    
    def get_behavior(self, ant: Ant) -> Optional[AntBehavior]:
        """Get behavior for an ant."""
        return self.behaviors.get(ant._id)
