"""
Level Module - Represents a vertical level in the world
"""

from typing import Dict, Tuple, Optional
from world.chunk import Chunk, CHUNK_SIZE
from world.tile import Tile, TileType


class Level:
    """
    Represents a single vertical level of the world.
    
    The world has multiple levels: surface (level 0) and underground levels
    (level 1, 2, 3, ...). Each level is a 2D grid of chunks.
    
    Attributes:
        level_id: The vertical level number (0 = surface)
        chunks: Dictionary mapping chunk coordinates to Chunk objects
    """
    
    def __init__(self, level_id: int = 0):
        """
        Initialize a level.
        
        Args:
            level_id: The vertical level number (0 = surface)
        """
        self.level_id = level_id
        self.chunks: Dict[Tuple[int, int], Chunk] = {}
        
    def get_chunk(self, chunk_x: int, chunk_y: int) -> Optional[Chunk]:
        """
        Get a chunk at the specified coordinates.
        
        Args:
            chunk_x: X coordinate in chunk space
            chunk_y: Y coordinate in chunk space
            
        Returns:
            Chunk object or None if not loaded
        """
        return self.chunks.get((chunk_x, chunk_y))
    
    def get_or_create_chunk(self, chunk_x: int, chunk_y: int) -> Chunk:
        """
        Get a chunk, creating it if it doesn't exist.
        
        Args:
            chunk_x: X coordinate in chunk space
            chunk_y: Y coordinate in chunk space
            
        Returns:
            Chunk object (existing or newly created)
        """
        key = (chunk_x, chunk_y)
        if key not in self.chunks:
            self.chunks[key] = Chunk(chunk_x, chunk_y, self.level_id)
        return self.chunks[key]
    
    def get_tile(self, world_x: int, world_y: int) -> Optional[Tile]:
        """
        Get a tile at world coordinates.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            
        Returns:
            Tile at position or None if chunk not loaded
        """
        chunk_x, chunk_y, local_x, local_y = Chunk.world_to_chunk(world_x, world_y)
        chunk = self.get_chunk(chunk_x, chunk_y)
        
        if chunk:
            return chunk.get_tile(local_x, local_y)
        return None
    
    def set_tile(self, world_x: int, world_y: int, tile: Tile) -> None:
        """
        Set a tile at world coordinates.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            tile: Tile to place
        """
        chunk_x, chunk_y, local_x, local_y = Chunk.world_to_chunk(world_x, world_y)
        chunk = self.get_or_create_chunk(chunk_x, chunk_y)
        chunk.set_tile(local_x, local_y, tile)
        
    def is_area_loaded(self, world_x: int, world_y: int, radius: int = 2) -> bool:
        """
        Check if all chunks in an area are loaded.
        
        Args:
            world_x: Center X coordinate
            world_y: Center Y coordinate
            radius: Radius in chunks to check
            
        Returns:
            True if all chunks in area are loaded
        """
        center_chunk_x, center_chunk_y, _, _ = Chunk.world_to_chunk(world_x, world_y)
        
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if (center_chunk_x + dx, center_chunk_y + dy) not in self.chunks:
                    return False
        return True
    
    def get_loaded_chunks(self) -> list[Chunk]:
        """
        Get list of all loaded chunks.
        
        Returns:
            List of loaded Chunk objects
        """
        return list(self.chunks.values())
    
    def unload_distant_chunks(self, center_x: int, center_y: int, 
                              keep_radius: int = 3) -> list[Tuple[int, int]]:
        """
        Unload chunks that are far from the center.
        
        Args:
            center_x: Center X coordinate in world space
            center_y: Center Y coordinate in world space
            keep_radius: Radius in chunks to keep loaded
            
        Returns:
            List of unloaded chunk coordinates
        """
        center_chunk_x, center_chunk_y, _, _ = Chunk.world_to_chunk(center_x, center_y)
        
        to_unload = []
        for (chunk_x, chunk_y) in list(self.chunks.keys()):
            dx = abs(chunk_x - center_chunk_x)
            dy = abs(chunk_y - center_chunk_y)
            
            if dx > keep_radius or dy > keep_radius:
                to_unload.append((chunk_x, chunk_y))
                
        for key in to_unload:
            del self.chunks[key]
            
        return to_unload
    
    @property
    def is_surface(self) -> bool:
        """Check if this is the surface level."""
        return self.level_id == 0
    
    @property
    def is_underground(self) -> bool:
        """Check if this is an underground level."""
        return self.level_id > 0
    
    def __len__(self) -> int:
        """Return number of loaded chunks."""
        return len(self.chunks)
