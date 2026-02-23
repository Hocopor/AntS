"""
Soldier Ant Module - Soldier ant specialization
"""

from dataclasses import dataclass
from typing import Optional
from ants.ant import Ant, AntType, AntState


@dataclass
class SoldierAnt(Ant):
    """
    Soldier ant - defends the colony from threats.
    
    Soldiers can:
    - Guard the colony entrance
    - Attack enemies
    - Respond to alarm pheromones
    
    Attributes:
        attack_power: Damage dealt per attack
        attack_range: Range in tiles for attacks
        guard_position: Position to guard
        patrol_radius: Radius for patrol behavior
    """
    
    ant_type: AntType = AntType.SOLDIER
    health: int = 150
    max_health: int = 150
    speed: float = 2.0
    attack_power: int = 20
    attack_range: float = 1.5
    guard_position: Optional[tuple] = None
    patrol_radius: int = 5
    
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
            
        self.energy -= 10
        self.state = AntState.ATTACKING
        target.take_damage(self.attack_power)
        return self.attack_power
        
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
        return (dx * dx + dy * dy) < 1.0  # Within 1 tile
        
    def respond_to_alarm(self, alarm_x: float, alarm_y: float) -> None:
        """
        Respond to an alarm pheromone.
        
        Args:
            alarm_x: Alarm X coordinate
            alarm_y: Alarm Y coordinate
        """
        self.set_target(alarm_x, alarm_y)
