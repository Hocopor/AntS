"""
Enemy Colony Module - AI-controlled rival ant colonies
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict, Set
from enum import Enum, auto
import random
import math

from colony import Colony
from ants.ant import Ant, AntType, AntState
from ants.worker_ant import WorkerAnt
from ants.soldier_ant import SoldierAnt
from ants.nurse_ant import NurseAnt
from ants.queen_ant import QueenAnt
from ants.ant_behavior import AntBehavior
from pheromones.pheromone_manager import PheromoneManager
from rooms.room_manager import RoomManager
from rooms.room import Room, RoomType
from core.config import get_config


class ColonyState(Enum):
    """States for enemy colony AI."""
    GROWING = auto()      # Expanding and gathering
    DEFENDING = auto()    # Under attack, defensive mode
    ATTACKING = auto()    # Aggressive, attacking player
    STRUGGLING = auto()   # Low resources, survival mode
    DEAD = auto()         # Queen killed, colony destroyed


class AIAction(Enum):
    """Actions the AI can take."""
    EXPAND = auto()       # Build new rooms
    GATHER = auto()       # Send workers to gather
    BREED = auto()        # Produce more ants
    ATTACK = auto()       # Send soldiers to attack
    DEFEND = auto()       # Recall soldiers to defend
    SCOUT = auto()        # Send scouts to explore


@dataclass
class EnemyColonyAI:
    """
    AI controller for enemy colony decision making.
    
    Handles:
    - Resource management decisions
    - Expansion planning
    - Military strategy
    - Response to threats
    
    Attributes:
        colony: The colony this AI controls
        state: Current AI state
        aggressiveness: How aggressive the AI is (0.0 - 1.0)
        expansion_rate: How fast to expand
        target_population: Desired population size
    """
    
    colony: 'EnemyColony' = None
    state: ColonyState = ColonyState.GROWING
    aggressiveness: float = 0.5
    expansion_rate: float = 1.0
    target_population: int = 50
    
    # Decision timers
    decision_cooldown: float = 0.0
    scout_cooldown: float = 0.0
    attack_cooldown: float = 0.0
    
    # Known information
    known_resources: List[Tuple[int, int, float]] = field(default_factory=list)  # (x, y, last_seen)
    known_enemies: List[Tuple[int, int, float]] = field(default_factory=list)  # Player colony positions
    player_colony_position: Optional[Tuple[int, int]] = None
    
    # Military
    soldiers_assigned_to_attack: Set[int] = field(default_factory=set)
    soldiers_assigned_to_defense: Set[int] = field(default_factory=set)
    
    def update(self, dt: float, world, player_colony=None, season_manager=None) -> None:
        """
        Update AI decision making.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            player_colony: Player's colony
            season_manager: Season manager for seasonal effects
        """
        if not self.colony or not self.colony.is_alive:
            return
        
        # Update cooldowns
        self.decision_cooldown -= dt
        self.scout_cooldown -= dt
        self.attack_cooldown -= dt
        
        # Update state based on colony status
        self._evaluate_state()
        
        # Make decisions periodically
        if self.decision_cooldown <= 0:
            self._make_decisions(world, player_colony, season_manager)
            self.decision_cooldown = random.uniform(2.0, 5.0)
        
        # Execute current strategy
        self._execute_strategy(dt, world, player_colony)
    
    def _evaluate_state(self) -> None:
        """Evaluate and update colony state."""
        if not self.colony.ant_manager.queen or not self.colony.ant_manager.queen.is_alive:
            self.state = ColonyState.DEAD
            return
        
        # Check resource levels
        food = self.colony.get_total_resource('food')
        population = self.colony.ant_manager.population if self.colony.ant_manager else 0
        
        # Determine state
        if food < 20:
            self.state = ColonyState.STRUGGLING
        elif self._is_under_threat():
            self.state = ColonyState.DEFENDING
        elif self._should_attack():
            self.state = ColonyState.ATTACKING
        else:
            self.state = ColonyState.GROWING
    
    def _is_under_threat(self) -> bool:
        """Check if colony is under threat."""
        # Check for nearby enemies
        if self.colony.ant_manager:
            for ant in self.colony.ant_manager.ants:
                if ant.ant_type == AntType.SOLDIER and ant.state == AntState.ATTACKING:
                    return True
        return False
    
    def _should_attack(self) -> bool:
        """Determine if colony should attack player."""
        if not self.player_colony_position:
            return False
        
        # Don't attack if struggling
        if self.state == ColonyState.STRUGGLING:
            return False
        
        # Check soldier count
        soldier_count = self.colony.ant_manager.soldier_count if self.colony.ant_manager else 0
        if soldier_count < 5:
            return False
        
        # Random chance based on aggressiveness
        return random.random() < self.aggressiveness * 0.1
    
    def _make_decisions(self, world, player_colony, season_manager) -> None:
        """Make strategic decisions."""
        # Update known information
        if player_colony:
            self.player_colony_position = player_colony.entrance_position
        
        # Decide on actions based on state
        if self.state == ColonyState.GROWING:
            self._decide_growth_actions(world, season_manager)
        elif self.state == ColonyState.ATTACKING:
            self._decide_attack_actions(player_colony)
        elif self.state == ColonyState.DEFENDING:
            self._decide_defense_actions()
        elif self.state == ColonyState.STRUGGLING:
            self._decide_survival_actions(world)
    
    def _decide_growth_actions(self, world, season_manager) -> None:
        """Decide actions for growth phase."""
        # Check if need more workers
        worker_count = self.colony.ant_manager.worker_count
        if worker_count < self.target_population * 0.6:
            self._assign_gathering_tasks(world)
        
        # Check if need more soldiers
        soldier_count = self.colony.ant_manager.soldier_count
        if soldier_count < self.target_population * 0.2:
            pass  # Queen will produce based on pheromones
        
        # Check if need expansion
        if self.colony.room_manager.room_count < 3:
            self._plan_expansion()
        
        # Send scouts
        if self.scout_cooldown <= 0:
            self._send_scouts(world)
            self.scout_cooldown = random.uniform(30.0, 60.0)
    
    def _decide_attack_actions(self, player_colony) -> None:
        """Decide actions for attack phase."""
        if not player_colony or not self.player_colony_position:
            return
        
        # Assign soldiers to attack
        if self.attack_cooldown <= 0:
            self._launch_attack(player_colony)
            self.attack_cooldown = random.uniform(20.0, 40.0)
    
    def _decide_defense_actions(self) -> None:
        """Decide actions for defense phase."""
        # Recall all soldiers to defend
        self._recall_soldiers()
    
    def _decide_survival_actions(self, world) -> None:
        """Decide actions for survival phase."""
        # Focus all workers on gathering
        self._assign_gathering_tasks(world, urgent=True)
    
    def _execute_strategy(self, dt: float, world, player_colony) -> None:
        """Execute current strategic actions."""
        # Update ant behaviors based on state
        if self.state == ColonyState.ATTACKING:
            self._update_attack_behavior(dt, player_colony)
        elif self.state == ColonyState.DEFENDING:
            self._update_defense_behavior(dt)
    
    def _assign_gathering_tasks(self, world, urgent: bool = False) -> None:
        """Assign workers to gather resources."""
        if not self.colony.ant_manager:
            return
        
        # Find idle workers
        for ant in self.colony.ant_manager.ants:
            if ant.ant_type == AntType.WORKER and ant.state == AntState.IDLE:
                # Find nearest resource
                resource_pos = self._find_nearest_resource(ant, world)
                if resource_pos:
                    behavior = self.colony.ant_manager.behaviors.get(ant._id)
                    if behavior:
                        behavior.assign_gather_task(resource_pos[0], resource_pos[1])
    
    def _find_nearest_resource(self, ant, world) -> Optional[Tuple[int, int]]:
        """Find nearest resource for ant."""
        # Check known resources first
        if self.known_resources:
            # Sort by distance
            ant_pos = (ant.x, ant.y)
            resources_with_dist = [
                (r[0], r[1], math.sqrt((r[0] - ant_pos[0])**2 + (r[1] - ant_pos[1])**2))
                for r in self.known_resources
            ]
            resources_with_dist.sort(key=lambda x: x[2])
            if resources_with_dist:
                return (resources_with_dist[0][0], resources_with_dist[0][1])
        
        # Random search direction
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(10, 30)
        return (int(ant.x + math.cos(angle) * distance),
                int(ant.y + math.sin(angle) * distance))
    
    def _plan_expansion(self) -> None:
        """Plan room expansion."""
        if not self.colony.room_manager:
            return
        
        # Decide what room to build
        room_type = random.choice([RoomType.WAREHOUSE, RoomType.BARRACKS, RoomType.NURSERY])
        self.colony._plan_new_room(room_type)
    
    def _send_scouts(self, world) -> None:
        """Send scouts to explore."""
        if not self.colony.ant_manager:
            return
        
        # Find a worker to scout
        for ant in self.colony.ant_manager.ants:
            if ant.ant_type == AntType.WORKER and ant.state == AntState.IDLE:
                # Send in random direction
                angle = random.uniform(0, 2 * math.pi)
                distance = random.uniform(30, 60)
                target_x = int(ant.x + math.cos(angle) * distance)
                target_y = int(ant.y + math.sin(angle) * distance)
                
                behavior = self.colony.ant_manager.behaviors.get(ant._id)
                if behavior:
                    behavior.assign_scout_task(target_x, target_y)
                break
    
    def _launch_attack(self, player_colony) -> None:
        """Launch attack on player colony."""
        if not player_colony or not self.player_colony_position:
            return
        
        # Get available soldiers
        soldiers = [ant for ant in self.colony.ant_manager.ants
                   if ant.ant_type == AntType.SOLDIER and ant.is_alive]
        
        # Assign half to attack
        attack_force = soldiers[:len(soldiers) // 2 + 1]
        for soldier in attack_force:
            self.soldiers_assigned_to_attack.add(soldier._id)
            soldier.set_target(self.player_colony_position[0], 
                              self.player_colony_position[1])
    
    def _recall_soldiers(self) -> None:
        """Recall soldiers to defend colony."""
        if not self.colony.entrance_position:
            return
        
        for ant in self.colony.ant_manager.ants:
            if ant.ant_type == AntType.SOLDIER:
                ant.set_guard_position(
                    self.colony.entrance_position[0],
                    self.colony.entrance_position[1] - 3
                )
    
    def _update_attack_behavior(self, dt: float, player_colony) -> None:
        """Update behavior of attacking soldiers."""
        for ant_id in list(self.soldiers_assigned_to_attack):
            ant = None
            for a in self.colony.ant_manager.ants:
                if a._id == ant_id:
                    ant = a
                    break
            
            if not ant or not ant.is_alive:
                self.soldiers_assigned_to_attack.discard(ant_id)
                continue
            
            # Check if reached target
            if self.player_colony_position:
                dist = math.sqrt((ant.x - self.player_colony_position[0])**2 + 
                               (ant.y - self.player_colony_position[1])**2)
                if dist < 5:
                    # Attack mode - look for player ants
                    pass
    
    def _update_defense_behavior(self, dt: float) -> None:
        """Update behavior of defending soldiers."""
        # Soldiers should stay near entrance
        pass
    
    def report_resource(self, x: int, y: int) -> None:
        """Report found resource location."""
        self.known_resources.append((x, y, 1.0))
        # Keep only recent reports
        if len(self.known_resources) > 50:
            self.known_resources = self.known_resources[-50:]
    
    def report_enemy(self, x: int, y: int) -> None:
        """Report enemy sighting."""
        self.known_enemies.append((x, y, 1.0))


@dataclass
class EnemyColony(Colony):
    """
    AI-controlled enemy colony.
    
    Extends Colony with AI decision making and
    player interaction mechanics.
    
    Attributes:
        ai: AI controller
        colony_color: Color for visual identification
        is_alive: Whether the colony is still active
        difficulty: Difficulty multiplier (affects growth rate, aggression)
    """
    
    ai: EnemyColonyAI = field(default_factory=EnemyColonyAI)
    colony_color: Tuple[int, int, int] = (200, 50, 50)  # Red by default
    is_alive: bool = True
    difficulty: float = 1.0
    colony_id: int = field(default_factory=lambda: random.randint(1000, 9999))
    
    # Relations with player
    relation_with_player: float = 0.0  # -1.0 (hostile) to 1.0 (friendly)
    
    def __post_init__(self):
        """Initialize AI reference."""
        self.ai.colony = self
    
    def initialize(self, entrance_x: int, entrance_y: int,
                  num_workers: int = 3, num_soldiers: int = 2,
                  num_nurses: int = 1, difficulty: float = 1.0) -> None:
        """
        Initialize enemy colony.
        
        Args:
            entrance_x: Entrance X coordinate
            entrance_y: Entrance Y coordinate
            num_workers: Starting workers
            num_soldiers: Starting soldiers
            num_nurses: Starting nurses
            difficulty: Difficulty multiplier
        """
        super().initialize(entrance_x, entrance_y, num_workers, num_soldiers, num_nurses)
        
        self.difficulty = difficulty
        self.entrance_position = (entrance_x, entrance_y)
        
        # Set AI parameters based on difficulty
        self.ai.aggressiveness = min(1.0, 0.3 + difficulty * 0.3)
        self.ai.expansion_rate = difficulty
        self.ai.target_population = int(30 + difficulty * 20)
        
        # Random color for this colony
        self.colony_color = (
            random.randint(150, 255),
            random.randint(50, 150),
            random.randint(50, 150)
        )
    
    def update(self, dt: float, world, enemy_manager=None, 
               player_colony=None, season_manager=None) -> None:
        """
        Update enemy colony.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            enemy_manager: Enemy manager (for predators)
            player_colony: Player's colony
            season_manager: Season manager
        """
        if not self.is_alive:
            return
        
        # Check if queen is alive
        if not self.ant_manager.queen or not self.ant_manager.queen.is_alive:
            self.is_alive = False
            return
        
        # Apply seasonal effects
        activity_modifier = 1.0
        if season_manager:
            activity_modifier = season_manager.ant_activity_modifier
            dt *= activity_modifier
        
        # Update base colony systems
        super().update(dt, world, enemy_manager)
        
        # Update AI
        self.ai.update(dt, world, player_colony, season_manager)
        
        # Check for combat with player ants
        if player_colony:
            self._check_combat(player_colony)
    
    def _check_combat(self, player_colony) -> None:
        """Check for combat with player colony ants."""
        if not player_colony.ant_manager:
            return
        
        for my_ant in self.ant_manager.ants:
            if not my_ant.is_alive or my_ant.ant_type != AntType.SOLDIER:
                continue
            
            for player_ant in player_colony.ant_manager.ants:
                if not player_ant.is_alive:
                    continue
                
                # Check distance
                dist = math.sqrt((my_ant.x - player_ant.x)**2 + 
                               (my_ant.y - player_ant.y)**2)
                
                if dist < 2.0:  # Combat range
                    self._initiate_combat(my_ant, player_ant)
    
    def _initiate_combat(self, my_ant, player_ant) -> None:
        """Initiate combat between ants."""
        # Both ants take damage
        if my_ant.ant_type == AntType.SOLDIER and hasattr(my_ant, 'attack_power'):
            player_ant.take_damage(my_ant.attack_power)
        
        if player_ant.ant_type == AntType.SOLDIER and hasattr(player_ant, 'attack_power'):
            my_ant.take_damage(player_ant.attack_power)
    
    def get_soldiers_for_attack(self) -> List[Ant]:
        """Get soldiers available for attack."""
        return [ant for ant in self.ant_manager.ants
                if ant.ant_type == AntType.SOLDIER and ant.is_alive]
    
    def get_info(self) -> Dict:
        """Get colony information for UI."""
        return {
            'population': self.ant_manager.population if self.ant_manager else 0,
            'soldiers': self.ant_manager.soldier_count if self.ant_manager else 0,
            'workers': self.ant_manager.worker_count if self.ant_manager else 0,
            'state': self.ai.state.name if self.ai else 'UNKNOWN',
            'is_alive': self.is_alive,
            'position': self.entrance_position,
            'color': self.colony_color
        }


@dataclass
class EnemyColonyManager:
    """
    Manages all enemy colonies in the game.
    
    Handles:
    - Colony creation and removal
    - Colony updates
    - Distance-based spawning
    - Performance optimization
    
    Attributes:
        colonies: List of enemy colonies
        max_colonies: Maximum number of enemy colonies
        min_distance_from_player: Minimum spawn distance from player
        max_distance_from_player: Maximum spawn distance from player
    """
    
    colonies: List[EnemyColony] = field(default_factory=list)
    max_colonies: int = 3
    min_distance_from_player: int = 80
    max_distance_from_player: int = 150
    spawn_cooldown: float = 0.0
    
    def update(self, dt: float, world, player_colony=None, 
               season_manager=None) -> None:
        """
        Update all enemy colonies.
        
        Args:
            dt: Delta time in seconds
            world: World instance
            player_colony: Player's colony
            season_manager: Season manager
        """
        # Update spawn cooldown
        self.spawn_cooldown -= dt
        
        # Remove dead colonies
        self.colonies = [c for c in self.colonies if c.is_alive]
        
        # Update living colonies
        for colony in self.colonies:
            colony.update(dt, world, None, player_colony, season_manager)
        
        # Spawn new colonies if needed
        if len(self.colonies) < self.max_colonies and self.spawn_cooldown <= 0:
            if player_colony:
                self._try_spawn_colony(world, player_colony)
                self.spawn_cooldown = random.uniform(60.0, 120.0)
    
    def _try_spawn_colony(self, world, player_colony) -> None:
        """Try to spawn a new enemy colony."""
        # Find valid position
        player_pos = player_colony.entrance_position
        
        for _ in range(10):  # Try 10 times
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(self.min_distance_from_player, 
                                     self.max_distance_from_player)
            
            x = int(player_pos[0] + math.cos(angle) * distance)
            y = int(player_pos[1] + math.sin(angle) * distance)
            
            # Check if position is valid (on surface)
            if self._is_valid_position(world, x, y):
                self._create_colony(x, y)
                break
    
    def _is_valid_position(self, world, x: int, y: int) -> bool:
        """Check if position is valid for colony."""
        # Check if not too close to other colonies
        for colony in self.colonies:
            dist = math.sqrt((x - colony.entrance_position[0])**2 + 
                           (y - colony.entrance_position[1])**2)
            if dist < 50:  # Minimum distance between colonies
                return False
        return True
    
    def _create_colony(self, x: int, y: int) -> EnemyColony:
        """Create a new enemy colony."""
        difficulty = random.uniform(0.5, 1.5)
        
        colony = EnemyColony()
        colony.initialize(
            entrance_x=x,
            entrance_y=y,
            num_workers=random.randint(2, 5),
            num_soldiers=random.randint(1, 3),
            num_nurses=random.randint(0, 2),
            difficulty=difficulty
        )
        
        self.colonies.append(colony)
        return colony
    
    def get_colony_at(self, x: float, y: float, radius: float = 10.0) -> Optional[EnemyColony]:
        """Get colony at position."""
        for colony in self.colonies:
            dist = math.sqrt((x - colony.entrance_position[0])**2 + 
                           (y - colony.entrance_position[1])**2)
            if dist < radius:
                return colony
        return None
    
    def get_all_enemy_ants(self) -> List[Ant]:
        """Get all ants from all enemy colonies."""
        ants = []
        for colony in self.colonies:
            ants.extend(colony.ant_manager.ants)
        return ants
    
    def get_enemy_ants_in_radius(self, x: float, y: float, radius: float) -> List[Ant]:
        """Get enemy ants within radius."""
        result = []
        for colony in self.colonies:
            for ant in colony.ant_manager.ants:
                if not ant.is_alive:
                    continue
                dist = math.sqrt((ant.x - x)**2 + (ant.y - y)**2)
                if dist < radius:
                    result.append(ant)
        return result
    
    def get_info(self) -> List[Dict]:
        """Get information about all colonies."""
        return [colony.get_info() for colony in self.colonies]
    
    @property
    def total_enemy_population(self) -> int:
        """Get total enemy population."""
        return sum(c.population for c in self.colonies if c.is_alive)
    
    @property
    def colony_count(self) -> int:
        """Get number of active colonies."""
        return len([c for c in self.colonies if c.is_alive])
