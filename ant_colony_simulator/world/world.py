"""
World Module - Main world management class
"""

import pygame
from typing import Dict, List, Optional, Tuple
from enum import Enum

from world.tile import Tile, TileType
from world.chunk import Chunk, CHUNK_SIZE
from world.level import Level
from world.camera import Camera
from world.world_generator import WorldGenerator


# Tile colors for rendering
TILE_COLORS = {
    TileType.DIRT: (139, 90, 43),      # Brown
    TileType.EMPTY: (20, 20, 30),       # Dark blue-black
    TileType.TUNNEL: (60, 40, 30),      # Dark brown
    TileType.ROOM: (80, 60, 40),        # Light brown
    TileType.GRASS: (34, 139, 34),      # Forest green
    TileType.STONE: (128, 128, 128),    # Gray
    TileType.WATER: (30, 144, 255),     # Dodger blue
    TileType.FOOD: (255, 165, 0),       # Orange
    TileType.ENTRANCE: (100, 100, 50),  # Olive
    TileType.VERTICAL_TUNNEL: (80, 80, 40),  # Dark olive
    TileType.QUEEN_CHAMBER: (255, 215, 0),  # Gold
    TileType.ROOT: (101, 67, 33),       # Dark brown (tree root)
    TileType.ROCK: (105, 105, 105),     # Dim gray
}


class World:
    """
    Main world management class.
    
    Manages all levels, chunks, and provides unified access to world data.
    
    Attributes:
        seed: World generation seed
        levels: Dictionary of level_id to Level objects
        generator: World generator instance
        current_level: Currently viewed level
    """
    
    def __init__(self, seed: int = 42):
        """
        Initialize the world.
        
        Args:
            seed: Random seed for world generation
        """
        self.seed = seed
        self.levels: Dict[int, Level] = {}
        self.generator = WorldGenerator(seed)
        self.current_level = 0
        
        # Initialize surface level
        self.levels[0] = Level(0)
        
        # Generate starting area
        self.generator.generate_starting_area(self.levels[0], 0, 0)
        
        # Initialize first underground level
        self.levels[1] = Level(1)
        self.generator.create_initial_tunnel(self.levels[1], 0, 0)
        
    def get_level(self, level_id: int) -> Optional[Level]:
        """
        Get a level by ID.
        
        Args:
            level_id: Level number (0 = surface)
            
        Returns:
            Level object or None if not exists
        """
        return self.levels.get(level_id)
    
    def get_or_create_level(self, level_id: int) -> Level:
        """
        Get a level, creating it if necessary.
        
        Args:
            level_id: Level number
            
        Returns:
            Level object
        """
        if level_id not in self.levels:
            self.levels[level_id] = Level(level_id)
        return self.levels[level_id]
    
    def get_tile(self, world_x: int, world_y: int, level_id: int = 0) -> Optional[Tile]:
        """
        Get a tile at world coordinates.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            level_id: Level number
            
        Returns:
            Tile at position or None if not loaded
        """
        level = self.get_level(level_id)
        if level:
            return level.get_tile(world_x, world_y)
        return None
    
    def set_tile(self, world_x: int, world_y: int, tile: Tile, 
                 level_id: int = 0) -> None:
        """
        Set a tile at world coordinates.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            tile: Tile to place
            level_id: Level number
        """
        level = self.get_or_create_level(level_id)
        level.set_tile(world_x, world_y, tile)
        
    def update(self, dt: float, camera: Camera) -> None:
        """
        Update world state.
        
        Args:
            dt: Delta time in seconds
            camera: Camera for determining active area
        """
        # Get visible area
        min_x, min_y, max_x, max_y = camera.get_visible_bounds()
        center_x, center_y = camera.get_visible_center()
        
        # Ensure chunks around visible area are loaded and generated
        self._ensure_chunks_loaded(min_x - CHUNK_SIZE, min_y - CHUNK_SIZE,
                                   max_x + CHUNK_SIZE, max_y + CHUNK_SIZE,
                                   self.current_level)
        
        # Unload distant chunks
        for level in self.levels.values():
            level.unload_distant_chunks(center_x, center_y, keep_radius=4)
            
    def _ensure_chunks_loaded(self, min_x: int, min_y: int, 
                              max_x: int, max_y: int, level_id: int) -> None:
        """
        Ensure all chunks in an area are loaded and generated.
        
        Args:
            min_x: Minimum X coordinate in tiles
            min_y: Minimum Y coordinate in tiles
            max_x: Maximum X coordinate in tiles
            max_y: Maximum Y coordinate in tiles
            level_id: Level to ensure chunks for
        """
        level = self.get_or_create_level(level_id)
        
        # Convert to chunk coordinates
        min_chunk_x, min_chunk_y, _, _ = Chunk.world_to_chunk(min_x, min_y)
        max_chunk_x, max_chunk_y, _, _ = Chunk.world_to_chunk(max_x, max_y)
        
        for chunk_x in range(min_chunk_x, max_chunk_x + 1):
            for chunk_y in range(min_chunk_y, max_chunk_y + 1):
                chunk = level.get_or_create_chunk(chunk_x, chunk_y)
                if not chunk.is_generated:
                    self.generator.generate_chunk(chunk)
                    
    def draw(self, screen: pygame.Surface, camera: Camera) -> None:
        """
        Render the visible world.
        
        Args:
            screen: Pygame surface to draw on
            camera: Camera for viewport
        """
        level = self.get_level(self.current_level)
        if not level:
            return
            
        # Get visible bounds
        min_x, min_y, max_x, max_y = camera.get_visible_bounds()
        
        # Calculate tile size with zoom
        tile_size = camera.scaled_tile_size
        
        # Draw visible tiles
        for world_y in range(min_y, max_y + 1):
            for world_x in range(min_x, max_x + 1):
                tile = level.get_tile(world_x, world_y)
                
                if tile:
                    screen_x, screen_y = camera.world_to_screen((world_x, world_y))
                    
                    # Get tile color
                    color = TILE_COLORS.get(tile.type, (100, 100, 100))
                    
                    # Draw tile
                    rect = pygame.Rect(screen_x, screen_y, tile_size, tile_size)
                    pygame.draw.rect(screen, color, rect)
                    
                    # Draw resource indicator
                    if tile.has_resource:
                        indicator_size = max(2, tile_size // 4)
                        indicator_color = (255, 255, 255)
                        pygame.draw.circle(
                            screen, indicator_color,
                            (screen_x + tile_size // 2, screen_y + tile_size // 2),
                            indicator_size
                        )
                        
    def dig_tile(self, world_x: int, world_y: int, 
                 level_id: int = 0, amount: int = 1) -> Tuple[bool, int]:
        """
        Attempt to dig a tile.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            level_id: Level number
            amount: Dig strength
            
        Returns:
            Tuple of (success, dirt_amount) where dirt_amount is how much
            dirt was produced
        """
        tile = self.get_tile(world_x, world_y, level_id)
        
        if tile and tile.is_diggable:
            was_diggable = tile.hardness > 0
            success = tile.dig(amount)
            
            if success:
                return (True, 1)  # Produced 1 unit of dirt
            elif was_diggable:
                return (True, 0)  # Partial dig
                
        return (False, 0)
    
    def harvest_resource(self, world_x: int, world_y: int, 
                        level_id: int = 0, amount: int = 1) -> Tuple[str, int]:
        """
        Harvest resources from a tile.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            level_id: Level number
            amount: Amount to harvest
            
        Returns:
            Tuple of (resource_type, amount_harvested)
        """
        tile = self.get_tile(world_x, world_y, level_id)
        
        if tile and tile.has_resource:
            harvested = tile.harvest(amount)
            resource_type = 'food' if tile.type == TileType.FOOD else 'water'
            return (resource_type, harvested)
            
        return ('', 0)
