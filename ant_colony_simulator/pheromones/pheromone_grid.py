"""
Pheromone Grid Module - Spatial storage for pheromones
"""

from typing import Dict, Tuple, List, Optional
from dataclasses import dataclass, field

from pheromones.pheromone import Pheromone, PheromoneType


@dataclass
class PheromoneGrid:
    """
    Grid-based storage for pheromones.
    
    Uses a sparse dictionary for efficient storage of only
    cells with active pheromones.
    
    Attributes:
        level: Vertical level this grid belongs to
        grid: Dictionary mapping (x, y, type) to Pheromone
    """
    
    level: int = 0
    grid: Dict[Tuple[int, int, PheromoneType], Pheromone] = field(default_factory=dict)
    
    def add_pheromone(self, x: int, y: int, 
                      pheromone_type: PheromoneType,
                      strength: float = 0.5) -> None:
        """
        Add or strengthen a pheromone at a position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            pheromone_type: Type of pheromone
            strength: Strength to add
        """
        key = (x, y, pheromone_type)
        
        if key in self.grid:
            self.grid[key].strengthen(strength)
        else:
            # Cap initial strength to max_strength from properties
            from pheromones.pheromone import PHEROMONE_PROPERTIES
            props = PHEROMONE_PROPERTIES.get(pheromone_type, {})
            max_strength = props.get('max_strength', 1.0)
            capped_strength = min(strength, max_strength)
            
            self.grid[key] = Pheromone(
                pheromone_type=pheromone_type,
                strength=capped_strength,
                x=x,
                y=y,
                level=self.level
            )
            
    def get_pheromone(self, x: int, y: int, 
                      pheromone_type: PheromoneType) -> Optional[Pheromone]:
        """
        Get a specific pheromone at a position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            pheromone_type: Type of pheromone
            
        Returns:
            Pheromone or None
        """
        return self.grid.get((x, y, pheromone_type))
    
    def get_all_pheromones_at(self, x: int, y: int) -> List[Pheromone]:
        """
        Get all pheromones at a position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            
        Returns:
            List of pheromones at position
        """
        result = []
        for ptype in PheromoneType:
            key = (x, y, ptype)
            if key in self.grid:
                result.append(self.grid[key])
        return result
    
    def get_strongest_pheromone(self, x: int, y: int,
                                pheromone_type: Optional[PheromoneType] = None) -> Optional[Pheromone]:
        """
        Get the strongest pheromone at a position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            pheromone_type: Optional type filter
            
        Returns:
            Strongest pheromone or None
        """
        pheromones = self.get_all_pheromones_at(x, y)
        
        if pheromone_type:
            pheromones = [p for p in pheromones if p.pheromone_type == pheromone_type]
            
        if not pheromones:
            return None
            
        return max(pheromones, key=lambda p: p.strength)
    
    def get_pheromones_in_radius(self, x: int, y: int, 
                                  radius: int,
                                  pheromone_type: Optional[PheromoneType] = None) -> List[Pheromone]:
        """
        Get all pheromones within a radius.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            radius: Search radius in tiles
            pheromone_type: Optional type filter
            
        Returns:
            List of pheromones in radius
        """
        result = []
        
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if dx * dx + dy * dy <= radius * radius:
                    px, py = x + dx, y + dy
                    
                    if pheromone_type:
                        p = self.get_pheromone(px, py, pheromone_type)
                        if p:
                            result.append(p)
                    else:
                        result.extend(self.get_all_pheromones_at(px, py))
                        
        return result
    
    def get_gradient(self, x: int, y: int, 
                     pheromone_type: PheromoneType,
                     radius: int = 3) -> Tuple[float, float]:
        """
        Calculate the gradient (direction of increase) for a pheromone type.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            pheromone_type: Type of pheromone
            radius: Search radius
            
        Returns:
            Tuple of (dx, dy) normalized direction vector
        """
        total_dx = 0.0
        total_dy = 0.0
        
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if dx == 0 and dy == 0:
                    continue
                    
                px, py = x + dx, y + dy
                p = self.get_pheromone(px, py, pheromone_type)
                
                if p:
                    # Weight by strength and inverse distance
                    distance = (dx * dx + dy * dy) ** 0.5
                    weight = p.strength / distance
                    total_dx += dx * weight
                    total_dy += dy * weight
                    
        # Normalize
        magnitude = (total_dx * total_dx + total_dy * total_dy) ** 0.5
        if magnitude > 0:
            return (total_dx / magnitude, total_dy / magnitude)
        return (0.0, 0.0)
    
    def remove_expired(self, threshold: float = 0.001) -> int:
        """
        Remove expired pheromones from the grid.
        
        Args:
            threshold: Minimum strength threshold
            
        Returns:
            Number of pheromones removed
        """
        to_remove = [
            key for key, p in self.grid.items()
            if p.is_expired(threshold)
        ]
        
        for key in to_remove:
            del self.grid[key]
            
        return len(to_remove)
    
    def clear(self) -> None:
        """Clear all pheromones from the grid."""
        self.grid.clear()
        
    def __len__(self) -> int:
        """Return number of active pheromones."""
        return len(self.grid)
    
    def __contains__(self, key: Tuple[int, int, PheromoneType]) -> bool:
        """Check if a pheromone exists."""
        return key in self.grid
