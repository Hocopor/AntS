"""
Pheromone Manager Module - Manages pheromone systems
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from pheromones.pheromone import Pheromone, PheromoneType
from pheromones.pheromone_grid import PheromoneGrid


@dataclass
class PheromoneManager:
    """
    Manages all pheromone grids and updates.
    
    Handles:
    - Multiple grids for different levels
    - Pheromone decay and diffusion
    - Queries from ants
    
    Attributes:
        grids: Dictionary mapping level_id to PheromoneGrid
        update_interval: Seconds between pheromone updates
        time_since_update: Time accumulator for updates
    """
    
    grids: Dict[int, PheromoneGrid] = field(default_factory=dict)
    update_interval: float = 0.1  # Update every 0.1 seconds
    time_since_update: float = 0.0
    
    def get_grid(self, level: int) -> PheromoneGrid:
        """
        Get or create a pheromone grid for a level.
        
        Args:
            level: Level number
            
        Returns:
            PheromoneGrid for the level
        """
        if level not in self.grids:
            self.grids[level] = PheromoneGrid(level=level)
        return self.grids[level]
    
    def add_pheromone(self, x: int, y: int, 
                      pheromone_type: PheromoneType,
                      strength: float = 0.5,
                      level: int = 0) -> None:
        """
        Add a pheromone to the grid.
        
        Args:
            x: X coordinate
            y: Y coordinate
            pheromone_type: Type of pheromone
            strength: Initial strength
            level: Level number
        """
        grid = self.get_grid(level)
        grid.add_pheromone(x, y, pheromone_type, strength)
        
    def get_pheromone(self, x: int, y: int,
                      pheromone_type: PheromoneType,
                      level: int = 0) -> Optional[Pheromone]:
        """
        Get a specific pheromone.
        
        Args:
            x: X coordinate
            y: Y coordinate
            pheromone_type: Type of pheromone
            level: Level number
            
        Returns:
            Pheromone or None
        """
        grid = self.get_grid(level)
        return grid.get_pheromone(x, y, pheromone_type)
    
    def get_strongest_in_radius(self, x: int, y: int,
                                 radius: int,
                                 pheromone_type: PheromoneType,
                                 level: int = 0) -> Optional[Pheromone]:
        """
        Get the strongest pheromone of a type in a radius.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            radius: Search radius
            pheromone_type: Type of pheromone
            level: Level number
            
        Returns:
            Strongest pheromone or None
        """
        grid = self.get_grid(level)
        pheromones = grid.get_pheromones_in_radius(x, y, radius, pheromone_type)
        
        if not pheromones:
            return None
            
        return max(pheromones, key=lambda p: p.strength)
    
    def get_gradient(self, x: int, y: int,
                     pheromone_type: PheromoneType,
                     level: int = 0,
                     radius: int = 3) -> Tuple[float, float]:
        """
        Get the gradient direction for following a pheromone trail.
        
        Args:
            x: Center X coordinate
            y: Center Y coordinate
            pheromone_type: Type of pheromone
            level: Level number
            radius: Search radius
            
        Returns:
            Normalized direction vector (dx, dy)
        """
        grid = self.get_grid(level)
        return grid.get_gradient(x, y, pheromone_type, radius)
    
    def update(self, dt: float) -> None:
        """
        Update all pheromone grids.
        
        Args:
            dt: Delta time in seconds
        """
        self.time_since_update += dt
        
        # Only update at intervals for performance
        if self.time_since_update < self.update_interval:
            return
            
        self.time_since_update = 0.0
        
        # Process each grid
        for grid in self.grids.values():
            self._update_grid(grid)
            
    def _update_grid(self, grid: PheromoneGrid) -> None:
        """
        Update a single pheromone grid.
        
        Args:
            grid: Grid to update
        """
        # Collect diffusion contributions
        diffusion_contributions: Dict[Tuple[int, int, PheromoneType], float] = {}
        
        for key, pheromone in list(grid.grid.items()):
            # Apply decay
            pheromone.decay(self.update_interval)
            
            # Calculate diffusion (only for stronger pheromones)
            if pheromone.strength > 0.1:  # Only diffuse stronger pheromones
                for nx, ny, amount in pheromone.diffuse_to_neighbors():
                    nkey = (nx, ny, pheromone.pheromone_type)
                    if nkey not in diffusion_contributions:
                        diffusion_contributions[nkey] = 0.0
                    # Limit diffusion amount to prevent accumulation
                    diffusion_contributions[nkey] += min(amount, 0.1)
                
        # Apply diffusion contributions with capping
        for (nx, ny, ptype), amount in diffusion_contributions.items():
            if amount > 0.01:  # Higher threshold to reduce noise
                # Cap the amount to prevent over-accumulation
                capped_amount = min(amount, 0.15)
                grid.add_pheromone(nx, ny, ptype, capped_amount)
                
        # Remove expired pheromones
        grid.remove_expired()
        
    def leave_home_trail(self, x: int, y: int, level: int = 0) -> None:
        """
        Leave a home path pheromone (for returning to colony).
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
        """
        self.add_pheromone(x, y, PheromoneType.HOME_PATH, 0.3, level)
        
    def leave_food_trail(self, x: int, y: int, level: int = 0) -> None:
        """
        Leave a food pheromone (for leading to food).
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
        """
        self.add_pheromone(x, y, PheromoneType.FOOD, 0.4, level)
        
    def leave_fear_trail(self, x: int, y: int, level: int = 0) -> None:
        """
        Leave a fear/alarm pheromone.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
        """
        self.add_pheromone(x, y, PheromoneType.FEAR, 0.8, level)
        
    def leave_interaction_trail(self, x: int, y: int, level: int = 0) -> None:
        """
        Leave an interaction pheromone.
        
        Args:
            x: X coordinate
            y: Y coordinate
            level: Level number
        """
        self.add_pheromone(x, y, PheromoneType.INTERACTION, 0.2, level)
        
    def clear_level(self, level: int) -> None:
        """
        Clear all pheromones from a level.
        
        Args:
            level: Level to clear
        """
        if level in self.grids:
            self.grids[level].clear()
            
    def get_total_pheromones(self) -> int:
        """Get total number of active pheromones across all levels."""
        return sum(len(grid) for grid in self.grids.values())
