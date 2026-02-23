"""
World Generator Module - Procedural world generation
"""

import random
import math
from typing import Optional

try:
    import noise
    HAS_NOISE = True
except ImportError:
    HAS_NOISE = False

from world.tile import Tile, TileType
from world.chunk import Chunk, CHUNK_SIZE
from world.level import Level


class WorldGenerator:
    """
    Procedural world generator using Perlin noise.
    
    Generates terrain for surface and underground levels.
    
    Attributes:
        seed: Random seed for generation
        random: Random instance for deterministic generation
    """
    
    def __init__(self, seed: int = 42):
        """
        Initialize the world generator.
        
        Args:
            seed: Random seed for reproducible generation
        """
        self.seed = seed
        self.random = random.Random(seed)
        
        # Noise parameters
        self.surface_scale = 0.02  # Scale for surface features
        self.cave_scale = 0.05     # Scale for cave features
        self.resource_chance = 0.02  # Chance for resource placement
        
    def generate_chunk(self, chunk: Chunk) -> None:
        """
        Generate terrain for a chunk.
        
        Args:
            chunk: Chunk to generate
        """
        if chunk.is_generated:
            return
            
        if chunk.level == 0:
            self._generate_surface_chunk(chunk)
        else:
            self._generate_underground_chunk(chunk)
            
        chunk.is_generated = True
        
    def _generate_surface_chunk(self, chunk: Chunk) -> None:
        """
        Generate surface level terrain.
        
        Args:
            chunk: Chunk to generate
        """
        for local_y in range(CHUNK_SIZE):
            for local_x in range(CHUNK_SIZE):
                world_x, world_y = chunk.get_world_position(local_x, local_y)
                
                # Generate height using noise or simple algorithm
                if HAS_NOISE:
                    height = noise.pnoise2(
                        world_x * self.surface_scale,
                        world_y * self.surface_scale,
                        octaves=4,
                        base=self.seed
                    )
                else:
                    # Fallback: simple pseudo-random height
                    height = self._simple_noise(world_x, world_y)
                
                # Determine tile type based on height
                tile = self._get_surface_tile(world_x, world_y, height)
                chunk.set_tile(local_x, local_y, tile)
                
    def _generate_underground_chunk(self, chunk: Chunk) -> None:
        """
        Generate underground level terrain.
        
        Args:
            chunk: Chunk to generate
        """
        for local_y in range(CHUNK_SIZE):
            for local_x in range(CHUNK_SIZE):
                world_x, world_y = chunk.get_world_position(local_x, local_y)
                
                # Underground is mostly dirt with some caves
                if HAS_NOISE:
                    cave_value = noise.pnoise2(
                        world_x * self.cave_scale,
                        world_y * self.cave_scale,
                        octaves=2,
                        base=self.seed + chunk.level * 1000
                    )
                else:
                    cave_value = self._simple_noise(world_x + chunk.level * 1000, world_y)
                
                if cave_value > 0.3:  # Cave
                    tile = Tile(type=TileType.EMPTY, level=chunk.level)
                else:  # Solid dirt
                    tile = Tile.create_dirt(level=chunk.level)
                    
                chunk.set_tile(local_x, local_y, tile)
                
    def _get_surface_tile(self, world_x: int, world_y: int, height: float) -> Tile:
        """
        Determine surface tile type based on position and height.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            height: Noise height value
            
        Returns:
            Appropriate Tile for this position
        """
        # Water in low areas
        if height < -0.3:
            return Tile.create_water(amount=100)
            
        # Stone in high areas
        if height > 0.5:
            return Tile(type=TileType.STONE, level=0)
            
        # Grass is default
        tile = Tile.create_grass()
        
        # Random resource placement
        resource_roll = self._seeded_random(world_x, world_y, 'resource')
        if resource_roll < self.resource_chance:
            # Place food
            return Tile.create_food(amount=self.random.randint(30, 80))
        elif resource_roll < self.resource_chance * 1.5:
            # Place water puddle
            return Tile.create_water(amount=self.random.randint(50, 100))
            
        return tile
    
    def _simple_noise(self, x: int, y: int) -> float:
        """
        Simple pseudo-random noise function (fallback when noise library unavailable).
        
        Args:
            x: X coordinate
            y: Y coordinate
            
        Returns:
            Noise value between -1 and 1
        """
        n = int(x * 374761393 + y * 668265263 + self.seed)
        n = (n << 13) ^ n
        return 1.0 - ((n * (n * n * 15731 + 789221) + 1376312589) & 0x7fffffff) / 1073741824.0
    
    def _seeded_random(self, x: int, y: int, context: str = '') -> float:
        """
        Get a deterministic random value for a position.
        
        Args:
            x: X coordinate
            y: Y coordinate
            context: Additional context string for variation
            
        Returns:
            Random value between 0 and 1
        """
        n = hash((x, y, context, self.seed))
        self.random.seed(n)
        return self.random.random()
    
    def generate_starting_area(self, level: Level, center_x: int = 0, 
                               center_y: int = 0) -> None:
        """
        Generate the starting colony area.
        
        Creates a small cleared area with entrance on surface
        and initial tunnel system.
        
        Args:
            level: Level to generate on
            center_x: Center X coordinate
            center_y: Center Y coordinate
        """
        # Generate chunks around starting area
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                chunk_x, chunk_y, _, _ = Chunk.world_to_chunk(
                    center_x + dx * CHUNK_SIZE // 2,
                    center_y + dy * CHUNK_SIZE // 2
                )
                chunk = level.get_or_create_chunk(chunk_x, chunk_y)
                self.generate_chunk(chunk)
        
        # Clear starting area on surface
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                level.set_tile(center_x + dx, center_y + dy, Tile.create_grass())
                
        # Create entrance
        level.set_tile(center_x, center_y, Tile(type=TileType.ENTRANCE, level=0))
        
    def create_initial_tunnel(self, underground_level: Level, 
                             entrance_x: int, entrance_y: int) -> None:
        """
        Create initial tunnel from entrance to first underground room.
        
        Args:
            underground_level: Underground level to create tunnel on
            entrance_x: X coordinate of surface entrance
            entrance_y: Y coordinate of surface entrance
        """
        # Generate chunks around tunnel area
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                chunk_x, chunk_y, _, _ = Chunk.world_to_chunk(
                    entrance_x + dx * CHUNK_SIZE // 2,
                    entrance_y + dy * CHUNK_SIZE // 2
                )
                chunk = underground_level.get_or_create_chunk(chunk_x, chunk_y)
                self.generate_chunk(chunk)
        
        # Create vertical shaft
        for depth in range(5):
            tile = Tile(type=TileType.TUNNEL, level=underground_level.level_id)
            underground_level.set_tile(entrance_x, entrance_y - depth, tile)
            
        # Create small starting chamber
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                tile = Tile(type=TileType.ROOM, level=underground_level.level_id)
                underground_level.set_tile(entrance_x + dx, entrance_y - 5 + dy, tile)
