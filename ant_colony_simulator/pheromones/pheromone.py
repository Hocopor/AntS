"""
Pheromone Module - Pheromone types and data
"""

from enum import Enum, auto
from dataclasses import dataclass


class PheromoneType(Enum):
    """Types of pheromones used by ants."""
    
    HOME_PATH = auto()      # Trail back to colony
    FOOD = auto()           # Trail to food source
    FEAR = auto()           # Alarm/danger signal
    INTERACTION = auto()    # For feeding and care coordination


# Pheromone properties
PHEROMONE_PROPERTIES = {
    PheromoneType.HOME_PATH: {
        'decay_rate': 0.01,      # How fast it evaporates
        'diffusion_rate': 0.1,   # How much spreads to neighbors
        'max_strength': 1.0,
        'color': (0, 255, 0),    # Green
    },
    PheromoneType.FOOD: {
        'decay_rate': 0.015,
        'diffusion_rate': 0.15,
        'max_strength': 1.0,
        'color': (255, 165, 0),  # Orange
    },
    PheromoneType.FEAR: {
        'decay_rate': 0.05,      # Evaporates quickly
        'diffusion_rate': 0.3,   # Spreads fast
        'max_strength': 1.0,
        'color': (255, 0, 0),    # Red
    },
    PheromoneType.INTERACTION: {
        'decay_rate': 0.02,
        'diffusion_rate': 0.05,
        'max_strength': 0.5,
        'color': (255, 255, 0),  # Yellow
    },
}


@dataclass
class Pheromone:
    """
    Represents a pheromone at a specific location.
    
    Attributes:
        pheromone_type: Type of this pheromone
        strength: Current strength (0.0 to 1.0)
        x: X coordinate in tile space
        y: Y coordinate in tile space
        level: Vertical level
    """
    
    pheromone_type: PheromoneType
    strength: float
    x: int
    y: int
    level: int = 0
    
    @property
    def properties(self) -> dict:
        """Get properties for this pheromone type."""
        return PHEROMONE_PROPERTIES.get(self.pheromone_type, {})
    
    @property
    def decay_rate(self) -> float:
        """Get decay rate for this pheromone."""
        return self.properties.get('decay_rate', 0.01)
    
    @property
    def diffusion_rate(self) -> float:
        """Get diffusion rate for this pheromone."""
        return self.properties.get('diffusion_rate', 0.1)
    
    @property
    def max_strength(self) -> float:
        """Get maximum strength for this pheromone."""
        return self.properties.get('max_strength', 1.0)
    
    @property
    def color(self) -> tuple:
        """Get display color for this pheromone."""
        return self.properties.get('color', (255, 255, 255))
    
    def decay(self, dt: float) -> None:
        """
        Apply decay to pheromone strength.
        
        Args:
            dt: Delta time in seconds
        """
        self.strength *= (1 - self.decay_rate * dt)
        
    def is_expired(self, threshold: float = 0.001) -> bool:
        """
        Check if pheromone has expired.
        
        Args:
            threshold: Minimum strength threshold
            
        Returns:
            True if strength below threshold
        """
        return self.strength < threshold
    
    def strengthen(self, amount: float) -> None:
        """
        Increase pheromone strength.
        
        Args:
            amount: Amount to add
        """
        self.strength = min(self.max_strength, self.strength + amount)
        
    def diffuse_to_neighbors(self) -> list:
        """
        Calculate diffusion amounts for neighboring cells.
        
        Returns:
            List of (x, y, amount) tuples for neighbors
        """
        if self.strength < 0.01:
            return []
            
        # 4-directional neighbors
        neighbors = [
            (self.x - 1, self.y),
            (self.x + 1, self.y),
            (self.x, self.y - 1),
            (self.x, self.y + 1),
        ]
        
        # Amount to spread to each neighbor
        spread_amount = self.strength * self.diffusion_rate / 4
        
        return [(nx, ny, spread_amount) for nx, ny in neighbors]
