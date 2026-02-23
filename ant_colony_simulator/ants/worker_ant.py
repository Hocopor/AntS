"""
Worker Ant Module - Worker ant specialization
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from ants.ant import Ant, AntType, AntState


@dataclass
class WorkerAnt(Ant):
    """
    Worker ant - performs various tasks for the colony.
    
    Workers can:
    - Search for food and water
    - Dig tunnels and rooms
    - Carry resources
    - Build structures
    
    Attributes:
        dig_power: How much hardness can be removed per dig
        carry_capacity: Maximum resources that can be carried
        task: Current assigned task
    """
    
    ant_type: AntType = AntType.WORKER
    health: int = 80
    max_health: int = 80
    speed: float = 2.5
    dig_power: int = 1
    carry_capacity: int = 10
    task: Optional[str] = None  # 'dig', 'gather', 'build', None
    
    def dig(self, hardness: int) -> int:
        """
        Attempt to dig through terrain.
        
        Args:
            hardness: Current hardness of the tile
            
        Returns:
            Amount of hardness removed
        """
        if self.energy < 5:
            return 0
            
        self.energy -= 5
        self.state = AntState.DIGGING
        return min(self.dig_power, hardness)
        
    def can_carry_more(self, amount: int = 1) -> bool:
        """
        Check if ant can carry more resources.
        
        Args:
            amount: Amount to check
            
        Returns:
            True if can carry
        """
        return self.carrying_amount + amount <= self.carry_capacity
        
    def gather_resource(self, resource_type: str, amount: int) -> int:
        """
        Gather a resource from the world.
        
        Args:
            resource_type: Type of resource
            amount: Available amount
            
        Returns:
            Amount actually gathered
        """
        can_take = min(amount, self.carry_capacity - self.carrying_amount)
        if can_take > 0:
            self.pick_up(resource_type, can_take)
            return can_take
        return 0
        
    def assign_task(self, task: str) -> None:
        """
        Assign a task to this worker.
        
        Args:
            task: Task to assign ('dig', 'gather', 'build')
        """
        self.task = task
        self.state = AntState.IDLE
        
    def clear_task(self) -> None:
        """Clear current task."""
        self.task = None
        self.state = AntState.IDLE
