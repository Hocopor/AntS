"""
Worker Ant Module - Worker ant specialization

Implements worker ant behavior according to technical specification:
- Search for food on surface (not underground!)
- Carry found food to warehouse
- Dig tunnels and rooms
- Carry dirt to surface when digging
- Can feed/water queen when needed
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from ants.ant import Ant, AntType, AntState


@dataclass
class WorkerAnt(Ant):
    """
    Worker ant - performs various tasks for the colony.
    
    Workers are the primary labor force:
    - Forage for food on the surface
    - Dig tunnels and rooms underground
    - Carry resources to storage
    - Feed and water the queen when needed
    
    Attributes:
        dig_power: How much hardness can be removed per dig
        carry_capacity: Maximum resources that can be carried
        task: Current assigned task
        foraging_level: Which level to forage on (0 = surface)
    """
    
    ant_type: AntType = AntType.WORKER
    health: int = 80
    max_health: int = 80
    speed: float = 2.5
    dig_power: int = 1
    carry_capacity: int = 10
    task: Optional[str] = None  # 'dig', 'gather', 'build', 'forage', None
    
    # Foraging state
    foraging_level: int = 0  # 0 = surface
    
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
            task: Task to assign ('dig', 'gather', 'build', 'forage')
        """
        self.task = task
        if task == 'forage':
            self.state = AntState.MOVING
        elif task == 'dig':
            self.state = AntState.DIGGING
        elif task == 'build':
            self.state = AntState.IDLE
        else:
            self.state = AntState.IDLE
        
    def clear_task(self) -> None:
        """Clear current task."""
        self.task = None
        self.state = AntState.IDLE
    
    def is_on_surface(self) -> bool:
        """Check if worker is on surface level."""
        return self.level == 0
    
    def go_to_surface(self) -> None:
        """Set worker to go to surface."""
        self.level = 0
    
    def go_underground(self) -> None:
        """Set worker to go underground."""
        self.level = 1
    
    def get_carrying_description(self) -> str:
        """Get description of what worker is carrying."""
        if not self.is_carrying:
            return "Ничего"
        
        descriptions = {
            'food': f"Еда ({self.carrying_amount})",
            'water': f"Вода ({self.carrying_amount})",
            'dirt': f"Земля ({self.carrying_amount})",
        }
        return descriptions.get(self.carrying, f"Неизвестно ({self.carrying_amount})")
    
    def get_status_description(self) -> str:
        """Get detailed status description for UI."""
        status_parts = []
        
        # State
        state_names = {
            AntState.IDLE: "Отдыхает",
            AntState.MOVING: "Движется",
            AntState.DIGGING: "Роет",
            AntState.CARRYING: "Несёт груз",
            AntState.EATING: "Ест",
            AntState.DRINKING: "Пьёт",
            AntState.FLEEING: "Убегает",
        }
        status_parts.append(state_names.get(self.state, "Неизвестно"))
        
        # Location
        if self.level == 0:
            status_parts.append("на поверхности")
        else:
            status_parts.append(f"уровень {self.level}")
        
        # Carrying
        if self.is_carrying:
            status_parts.append(f"несёт: {self.get_carrying_description()}")
        
        # Needs
        if self.hunger > 70:
            status_parts.append("ГОЛОДЕН")
        if self.thirst > 70:
            status_parts.append("ХОЧЕТ ПИТЬ")
        
        return " | ".join(status_parts)
