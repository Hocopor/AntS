"""
Chunk Module - Chunk-based world storage for optimization
"""

from typing import Dict, Tuple, Optional
from world.tile import Tile, TileType


# Chunk size constants
CHUNK_SIZE = 64  # 64x64 tiles per chunk


class Chunk:
    """
    A fixed-size section of the world map.
    
    Chunks are used to optimize world storage and rendering by loading
    only the chunks near the camera.
    
    Attributes:
        x: Chunk X coordinate (in chunk space)
        y: Chunk Y coordinate (in chunk space)
        level: Vertical level this chunk belongs to
        tiles: 2D array of tiles [row][col]
        is_generated: Whether this chunk has been generated
        is_modified: Whether this chunk has been modified since generation
    """
    
    def __init__(self, chunk_x: int, chunk_y: int, level: int = 0):
        """
        Initialize an empty chunk.
        
        Args:
            chunk_x: X coordinate in chunk space
            chunk_y: Y coordinate in chunk space
            level: Vertical level (0 = surface)
        """
        self.chunk_x = chunk_x
        self.chunk_y = chunk_y
        self.level = level
        self.is_generated = False
        self.is_modified = False
        
        # Initialize empty tile storage
        # Using dict for sparse storage initially, will convert to list when generated
        self._tiles: Dict[Tuple[int, int], Tile] = {}
        
    def get_tile(self, local_x: int, local_y: int) -> Optional[Tile]:
        """
        Get a tile at local chunk coordinates.
        
        Args:
            local_x: X coordinate within chunk (0 to CHUNK_SIZE-1)
            local_y: Y coordinate within chunk (0 to CHUNK_SIZE-1)
            
        Returns:
            Tile at position or None if not set
        """
        return self._tiles.get((local_x, local_y))
    
    def set_tile(self, local_x: int, local_y: int, tile: Tile) -> None:
        """
        Set a tile at local chunk coordinates.
        
        Args:
            local_x: X coordinate within chunk (0 to CHUNK_SIZE-1)
            local_y: Y coordinate within chunk (0 to CHUNK_SIZE-1)
            tile: Tile to place
        """
        if 0 <= local_x < CHUNK_SIZE and 0 <= local_y < CHUNK_SIZE:
            self._tiles[(local_x, local_y)] = tile
            self.is_modified = True
            
    def get_world_position(self, local_x: int, local_y: int) -> Tuple[int, int]:
        """
        Convert local chunk coordinates to world coordinates.
        
        Args:
            local_x: X coordinate within chunk
            local_y: Y coordinate within chunk
            
        Returns:
            World coordinates (world_x, world_y)
        """
        world_x = self.chunk_x * CHUNK_SIZE + local_x
        world_y = self.chunk_y * CHUNK_SIZE + local_y
        return (world_x, world_y)
    
    @staticmethod
    def world_to_chunk(world_x: int, world_y: int) -> Tuple[int, int, int, int]:
        """
        Convert world coordinates to chunk and local coordinates.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            
        Returns:
            Tuple of (chunk_x, chunk_y, local_x, local_y)
        """
        chunk_x = world_x // CHUNK_SIZE
        chunk_y = world_y // CHUNK_SIZE
        local_x = world_x % CHUNK_SIZE
        local_y = world_y % CHUNK_SIZE
        
        # Handle negative coordinates
        if world_x < 0:
            chunk_x -= 1
            local_x = CHUNK_SIZE + local_x
        if world_y < 0:
            chunk_y -= 1
            local_y = CHUNK_SIZE + local_y
            
        return (chunk_x, chunk_y, local_x, local_y)
    
    def __contains__(self, pos: Tuple[int, int]) -> bool:
        """Check if a local position is within this chunk."""
        local_x, local_y = pos
        return 0 <= local_x < CHUNK_SIZE and 0 <= local_y < CHUNK_SIZE
    
    def __len__(self) -> int:
        """Return number of tiles in this chunk."""
        return len(self._tiles)
    
    def iter_tiles(self):
        """Iterate over all tiles in this chunk."""
        for (local_x, local_y), tile in self._tiles.items():
            yield local_x, local_y, tile
