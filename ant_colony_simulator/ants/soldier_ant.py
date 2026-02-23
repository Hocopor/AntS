"""
Soldier Ant Module - Soldier ant specialization

Implements soldier ant behavior according to technical specification:
- 30% guard entrance on surface
- 70% stay in barracks or patrol inside
- Respond to fear pheromone
- Attack enemies
- Retreat when overwhelmed (≤3 soldiers left)
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from ants.ant import Ant, AntType, AntState
import math


@dataclass
class SoldierAnt(Ant):
    """
    Soldier ant - defends the colony from threats.
    
    Soldiers are the colony's defense force:
    - Guard the colony entrance (30% on surface)
    - Patrol inside the colony (70%)
    - Respond to alarm/fear pheromones
    - Attack enemies on sight
    - Retreat when outnumbered
    
    Attributes:
        attack_power: Damage dealt per attack
        attack_range: Range in tiles for attacks
        guard_position: Position to guard
        patrol_radius: Radius for patrol behavior
        is_entrance_guard: Whether this soldier guards the entrance
        retreat_threshold: Number of soldiers below which retreat happens
    """
    
    ant_type: AntType = AntType.SOLDIER
    health: int = 150
    max_health: int = 150
    speed: float = 2.0
    attack_power: int = 20
    attack_range: float = 1.5
    guard_position: Optional[Tuple[float, float]] = None
    patrol_radius: int = 5
    
    # Guard duty assignment
    is_entrance_guard: bool = False
    retreat_threshold: int = 3
    
    # Combat state
    last_attack_time: float = 0.0
    attack_cooldown: float = 1.0  # Seconds between attacks
    kills: int = 0
    
    def attack(self, target: 'Ant') -> int:
        """
        Attack a target.
        
        Args:
            target: Target ant or enemy to attack
            
        Returns:
            Damage dealt
        """
        if self.energy < 10:
            return 0
        
        # Check cooldown
        if self.last_attack_time < self.attack_cooldown:
            return 0
            
        self.energy -= 10
        self.state = AntState.ATTACKING
        self.last_attack_time = 0.0
        
        # Deal damage
        if hasattr(target, 'take_damage'):
            target.take_damage(self.attack_power)
            
            # Check if target died
            if hasattr(target, 'is_alive') and not target.is_alive:
                self.kills += 1
                
        return self.attack_power
    
    def update_attack_cooldown(self, dt: float) -> None:
        """Update attack cooldown timer."""
        self.last_attack_time += dt
        
    def can_attack(self) -> bool:
        """Check if soldier can attack (cooldown ready)."""
        return self.last_attack_time >= self.attack_cooldown and self.energy >= 10
    
    def set_guard_position(self, x: float, y: float) -> None:
        """
        Set position to guard.
        
        Args:
            x: X coordinate
            y: Y coordinate
        """
        self.guard_position = (x, y)
        
    def is_on_guard(self) -> bool:
        """Check if soldier is at guard position."""
        if self.guard_position is None:
            return False
        dx = self.x - self.guard_position[0]
        dy = self.y - self.guard_position[1]
        return (dx * dx + dy * dy) < 2.0  # Within ~1.4 tiles
    
    def distance_to_guard_position(self) -> float:
        """Get distance to guard position."""
        if self.guard_position is None:
            return float('inf')
        dx = self.x - self.guard_position[0]
        dy = self.y - self.guard_position[1]
        return math.sqrt(dx * dx + dy * dy)
        
    def respond_to_alarm(self, alarm_x: float, alarm_y: float) -> None:
        """
        Respond to an alarm pheromone.
        
        Args:
            alarm_x: Alarm X coordinate
            alarm_y: Alarm Y coordinate
        """
        self.set_target(alarm_x, alarm_y)
        self.state = AntState.MOVING
    
    def should_retreat(self, alive_soldiers: int) -> bool:
        """
        Check if soldier should retreat.
        
        Args:
            alive_soldiers: Number of alive soldiers in colony
            
        Returns:
            True if should retreat
        """
        return alive_soldiers <= self.retreat_threshold and self.health < self.max_health * 0.5
    
    def get_status_description(self) -> str:
        """Get detailed status description for UI."""
        status_parts = []
        
        # State
        state_names = {
            AntState.IDLE: "Ожидает",
            AntState.MOVING: "Движется",
            AntState.ATTACKING: "Атакует",
            AntState.FLEEING: "Отступает",
        }
        status_parts.append(state_names.get(self.state, "Неизвестно"))
        
        # Duty
        if self.is_entrance_guard:
            status_parts.append("охрана входа")
        else:
            status_parts.append("внутренняя охрана")
        
        # Location
        if self.level == 0:
            status_parts.append("поверхность")
        else:
            status_parts.append(f"уровень {self.level}")
        
        # Health
        health_percent = self.health / self.max_health
        if health_percent < 0.3:
            status_parts.append(f"ЗДОРОВЬЕ: {int(health_percent * 100)}%")
        
        # Combat stats
        if self.kills > 0:
            status_parts.append(f"убийств: {self.kills}")
        
        return " | ".join(status_parts)
    
    def get_combat_readiness(self) -> float:
        """Get combat readiness score (0.0 to 1.0)."""
        health_factor = self.health / self.max_health
        energy_factor = self.energy / self.max_energy if hasattr(self, 'max_energy') else 1.0
        cooldown_factor = 1.0 if self.can_attack() else 0.5
        
        return (health_factor + energy_factor + cooldown_factor) / 3
