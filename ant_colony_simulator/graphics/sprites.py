"""
Sprites Module - Procedural sprite generation for game graphics
"""

import pygame
import math
import random
from typing import Dict, Tuple, Optional
from enum import Enum

from world.tile import TileType
from ants.ant import AntType, AntState


class SpriteGenerator:
    """
    Generates procedural sprites for game elements.
    
    Creates pixel-art style graphics for:
    - Tiles (grass, dirt, water, etc.)
    - Ants (different types with animations)
    - Resources and objects
    """
    
    # Base tile size
    TILE_SIZE = 16
    
    # Color palettes
    COLORS = {
        # Tile colors with variations
        'grass_base': (34, 139, 34),
        'grass_light': (50, 160, 50),
        'grass_dark': (25, 100, 25),
        
        'dirt_base': (139, 90, 43),
        'dirt_light': (160, 110, 60),
        'dirt_dark': (100, 65, 30),
        
        'tunnel_base': (60, 40, 30),
        'tunnel_light': (80, 55, 40),
        
        'room_base': (80, 60, 40),
        'room_light': (100, 75, 50),
        
        'stone_base': (128, 128, 128),
        'stone_light': (150, 150, 150),
        'stone_dark': (100, 100, 100),
        
        'water_base': (30, 144, 255),
        'water_light': (100, 180, 255),
        'water_dark': (20, 100, 200),
        
        'food_base': (255, 165, 0),
        'food_light': (255, 200, 100),
        'food_dark': (200, 130, 0),
        
        # Ant colors
        'worker_body': (139, 69, 19),
        'worker_light': (160, 90, 40),
        'worker_dark': (100, 50, 15),
        
        'soldier_body': (178, 34, 34),
        'soldier_light': (200, 60, 60),
        'soldier_dark': (140, 25, 25),
        
        'nurse_body': (255, 182, 193),
        'nurse_light': (255, 200, 210),
        'nurse_dark': (220, 150, 170),
        
        'queen_body': (255, 215, 0),
        'queen_light': (255, 235, 100),
        'queen_dark': (200, 170, 0),
        
        # UI colors
        'ui_bg': (40, 40, 50),
        'ui_border': (80, 80, 100),
        'ui_highlight': (100, 100, 120),
        'ui_text': (220, 220, 220),
        
        # Pheromone colors
        'pheromone_food': (255, 100, 100),
        'pheromone_home': (100, 255, 100),
        'pheromone_fear': (255, 50, 50),
        'pheromone_interaction': (100, 100, 255),
    }
    
    def __init__(self, tile_size: int = 16):
        """Initialize sprite generator with given tile size."""
        self.TILE_SIZE = tile_size
        self._sprite_cache: Dict[str, pygame.Surface] = {}
        
    def get_tile_sprite(self, tile_type: TileType, variation: int = 0) -> pygame.Surface:
        """
        Get a sprite for a tile type.
        
        Args:
            tile_type: Type of tile
            variation: Variation number for randomness
            
        Returns:
            pygame.Surface with the tile sprite
        """
        cache_key = f"tile_{tile_type.name}_{variation}"
        if cache_key in self._sprite_cache:
            return self._sprite_cache[cache_key]
            
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        
        if tile_type == TileType.GRASS:
            sprite = self._generate_grass_sprite(variation)
        elif tile_type == TileType.DIRT:
            sprite = self._generate_dirt_sprite(variation)
        elif tile_type == TileType.TUNNEL:
            sprite = self._generate_tunnel_sprite(variation)
        elif tile_type == TileType.ROOM:
            sprite = self._generate_room_sprite(variation)
        elif tile_type == TileType.STONE:
            sprite = self._generate_stone_sprite(variation)
        elif tile_type == TileType.WATER:
            sprite = self._generate_water_sprite(variation)
        elif tile_type == TileType.FOOD:
            sprite = self._generate_food_sprite(variation)
        elif tile_type == TileType.ENTRANCE:
            sprite = self._generate_entrance_sprite(variation)
        elif tile_type == TileType.QUEEN_CHAMBER:
            sprite = self._generate_queen_chamber_sprite(variation)
        elif tile_type == TileType.ROOT:
            sprite = self._generate_root_sprite(variation)
        elif tile_type == TileType.ROCK:
            sprite = self._generate_rock_sprite(variation)
        elif tile_type == TileType.VERTICAL_TUNNEL:
            sprite = self._generate_vertical_tunnel_sprite(variation)
        else:
            sprite = self._generate_empty_sprite()
            
        self._sprite_cache[cache_key] = sprite
        return sprite
        
    def _generate_grass_sprite(self, variation: int) -> pygame.Surface:
        """Generate grass tile sprite with grass blades."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        
        # Base ground color
        base_color = self.COLORS['dirt_base']
        sprite.fill(base_color)
        
        # Add grass blades on top
        random.seed(variation * 1000)
        for i in range(8):
            x = random.randint(0, self.TILE_SIZE - 1)
            height = random.randint(2, 5)
            color = random.choice([
                self.COLORS['grass_base'],
                self.COLORS['grass_light'],
                self.COLORS['grass_dark']
            ])
            pygame.draw.line(sprite, color, (x, 0), (x, height))
            
        # Add some ground texture
        for _ in range(3):
            x = random.randint(0, self.TILE_SIZE - 1)
            y = random.randint(6, self.TILE_SIZE - 1)
            color = self.COLORS['dirt_light']
            sprite.set_at((x, y), color)
            
        return sprite
        
    def _generate_dirt_sprite(self, variation: int) -> pygame.Surface:
        """Generate dirt tile sprite with texture."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['dirt_base'])
        
        random.seed(variation * 2000)
        
        # Add texture dots
        for _ in range(8):
            x = random.randint(0, self.TILE_SIZE - 1)
            y = random.randint(0, self.TILE_SIZE - 1)
            color = random.choice([
                self.COLORS['dirt_light'],
                self.COLORS['dirt_dark']
            ])
            sprite.set_at((x, y), color)
            
        # Add small rocks occasionally
        if random.random() < 0.3:
            x = random.randint(2, self.TILE_SIZE - 3)
            y = random.randint(2, self.TILE_SIZE - 3)
            pygame.draw.circle(sprite, self.COLORS['stone_dark'], (x, y), 1)
            
        return sprite
        
    def _generate_tunnel_sprite(self, variation: int) -> pygame.Surface:
        """Generate tunnel tile sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['tunnel_base'])
        
        random.seed(variation * 3000)
        
        # Add subtle texture
        for _ in range(4):
            x = random.randint(0, self.TILE_SIZE - 1)
            y = random.randint(0, self.TILE_SIZE - 1)
            sprite.set_at((x, y), self.COLORS['tunnel_light'])
            
        return sprite
        
    def _generate_room_sprite(self, variation: int) -> pygame.Surface:
        """Generate room tile sprite with floor pattern."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['room_base'])
        
        # Add floor pattern
        random.seed(variation * 4000)
        
        # Subtle pattern
        for i in range(0, self.TILE_SIZE, 4):
            for j in range(0, self.TILE_SIZE, 4):
                if (i + j) % 8 == 0:
                    pygame.draw.rect(sprite, self.COLORS['room_light'], 
                                   (i, j, 2, 2))
                                   
        return sprite
        
    def _generate_stone_sprite(self, variation: int) -> pygame.Surface:
        """Generate stone tile sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['stone_base'])
        
        random.seed(variation * 5000)
        
        # Add stone texture
        for _ in range(6):
            x = random.randint(0, self.TILE_SIZE - 1)
            y = random.randint(0, self.TILE_SIZE - 1)
            color = random.choice([
                self.COLORS['stone_light'],
                self.COLORS['stone_dark']
            ])
            sprite.set_at((x, y), color)
            
        return sprite
        
    def _generate_water_sprite(self, variation: int) -> pygame.Surface:
        """Generate water tile sprite with animation frames."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['water_base'])
        
        random.seed(variation * 6000)
        
        # Add water ripples
        for _ in range(3):
            x = random.randint(2, self.TILE_SIZE - 3)
            y = random.randint(2, self.TILE_SIZE - 3)
            pygame.draw.circle(sprite, self.COLORS['water_light'], (x, y), 2)
            
        # Add sparkles
        if random.random() < 0.5:
            x = random.randint(1, self.TILE_SIZE - 2)
            y = random.randint(1, self.TILE_SIZE - 2)
            sprite.set_at((x, y), (255, 255, 255))
            
        return sprite
        
    def _generate_food_sprite(self, variation: int) -> pygame.Surface:
        """Generate food source sprite (leaf/fruit)."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE), pygame.SRCALPHA)
        sprite.fill((0, 0, 0, 0))  # Transparent background
        
        center = self.TILE_SIZE // 2
        
        # Draw leaf shape
        pygame.draw.ellipse(sprite, self.COLORS['food_base'],
                          (2, 2, self.TILE_SIZE - 4, self.TILE_SIZE - 4))
        pygame.draw.ellipse(sprite, self.COLORS['food_light'],
                          (4, 4, self.TILE_SIZE - 8, self.TILE_SIZE - 8))
                          
        # Add leaf vein
        pygame.draw.line(sprite, self.COLORS['food_dark'],
                        (center, 3), (center, self.TILE_SIZE - 3), 1)
                        
        return sprite
        
    def _generate_entrance_sprite(self, variation: int) -> pygame.Surface:
        """Generate colony entrance sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['grass_base'])
        
        # Draw dark entrance hole
        center = self.TILE_SIZE // 2
        pygame.draw.circle(sprite, (30, 20, 10), 
                          (center, center), self.TILE_SIZE // 3)
        pygame.draw.circle(sprite, (50, 35, 20), 
                          (center, center), self.TILE_SIZE // 4)
                          
        return sprite
        
    def _generate_queen_chamber_sprite(self, variation: int) -> pygame.Surface:
        """Generate queen chamber sprite with royal pattern."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['room_base'])
        
        # Add golden accents
        center = self.TILE_SIZE // 2
        pygame.draw.circle(sprite, self.COLORS['queen_body'], 
                          (center, center), 3)
                          
        # Add decorative corners
        for x, y in [(1, 1), (self.TILE_SIZE-2, 1), 
                     (1, self.TILE_SIZE-2), (self.TILE_SIZE-2, self.TILE_SIZE-2)]:
            sprite.set_at((x, y), self.COLORS['queen_light'])
            
        return sprite
        
    def _generate_root_sprite(self, variation: int) -> pygame.Surface:
        """Generate tree root obstacle sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['dirt_base'])
        
        # Draw root
        random.seed(variation * 7000)
        color = (101, 67, 33)
        
        # Main root line
        start_x = random.randint(0, 4)
        start_y = random.randint(0, 4)
        end_x = random.randint(self.TILE_SIZE - 4, self.TILE_SIZE - 1)
        end_y = random.randint(self.TILE_SIZE - 4, self.TILE_SIZE - 1)
        
        pygame.draw.line(sprite, color, (start_x, start_y), (end_x, end_y), 3)
        pygame.draw.line(sprite, (80, 50, 25), (start_x, start_y), (end_x, end_y), 1)
        
        return sprite
        
    def _generate_rock_sprite(self, variation: int) -> pygame.Surface:
        """Generate small rock obstacle sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE), pygame.SRCALPHA)
        sprite.fill((0, 0, 0, 0))
        
        random.seed(variation * 8000)
        
        # Draw irregular rock shape
        center = self.TILE_SIZE // 2
        points = []
        for angle in range(0, 360, 45):
            r = random.randint(3, self.TILE_SIZE // 2 - 1)
            x = center + int(r * math.cos(math.radians(angle)))
            y = center + int(r * math.sin(math.radians(angle)))
            points.append((x, y))
            
        if len(points) >= 3:
            pygame.draw.polygon(sprite, self.COLORS['stone_base'], points)
            pygame.draw.polygon(sprite, self.COLORS['stone_dark'], points, 1)
            
        return sprite
        
    def _generate_vertical_tunnel_sprite(self, variation: int) -> pygame.Surface:
        """Generate vertical tunnel sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill(self.COLORS['tunnel_base'])
        
        # Draw shaft indication
        center = self.TILE_SIZE // 2
        pygame.draw.rect(sprite, (40, 25, 15), 
                        (center - 2, 0, 4, self.TILE_SIZE))
                        
        return sprite
        
    def _generate_empty_sprite(self) -> pygame.Surface:
        """Generate empty/void sprite."""
        sprite = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE))
        sprite.fill((20, 20, 30))
        return sprite
        
    def get_ant_sprite(self, ant_type: AntType, state: AntState, 
                       frame: int = 0, direction: float = 0) -> pygame.Surface:
        """
        Get animated sprite for an ant.
        
        Args:
            ant_type: Type of ant
            state: Current ant state
            frame: Animation frame number
            direction: Facing direction in degrees
            
        Returns:
            pygame.Surface with ant sprite
        """
        cache_key = f"ant_{ant_type.name}_{state.name}_{frame}_{int(direction)}"
        if cache_key in self._sprite_cache:
            return self._sprite_cache[cache_key]
            
        sprite = self._generate_ant_sprite(ant_type, state, frame, direction)
        self._sprite_cache[cache_key] = sprite
        return sprite
        
    def _generate_ant_sprite(self, ant_type: AntType, state: AntState,
                             frame: int, direction: float) -> pygame.Surface:
        """Generate ant sprite with animation."""
        size = self.TILE_SIZE
        
        # Queen is larger
        if ant_type == AntType.QUEEN:
            size = int(self.TILE_SIZE * 1.5)
            
        sprite = pygame.Surface((size, size), pygame.SRCALPHA)
        sprite.fill((0, 0, 0, 0))
        
        # Get colors based on ant type
        if ant_type == AntType.WORKER:
            body_color = self.COLORS['worker_body']
            light_color = self.COLORS['worker_light']
            dark_color = self.COLORS['worker_dark']
        elif ant_type == AntType.SOLDIER:
            body_color = self.COLORS['soldier_body']
            light_color = self.COLORS['soldier_light']
            dark_color = self.COLORS['soldier_dark']
        elif ant_type == AntType.NURSE:
            body_color = self.COLORS['nurse_body']
            light_color = self.COLORS['nurse_light']
            dark_color = self.COLORS['nurse_dark']
        else:  # QUEEN
            body_color = self.COLORS['queen_body']
            light_color = self.COLORS['queen_light']
            dark_color = self.COLORS['queen_dark']
            
        center = size // 2
        
        # Animation offset
        anim_offset = math.sin(frame * 0.5) * 1 if state == AntState.MOVING else 0
        
        # Body size based on type
        body_size = size // 4
        if ant_type == AntType.SOLDIER:
            body_size = size // 3
        elif ant_type == AntType.QUEEN:
            body_size = size // 2
            
        # Draw ant body (three segments)
        # Head
        head_x = center + int(anim_offset)
        head_y = center - body_size
        pygame.draw.circle(sprite, body_color, (head_x, head_y), body_size // 2)
        pygame.draw.circle(sprite, light_color, (head_x - 1, head_y - 1), body_size // 4)
        
        # Thorax
        thorax_x = center
        thorax_y = center
        pygame.draw.circle(sprite, body_color, (thorax_x, thorax_y), body_size // 2)
        pygame.draw.circle(sprite, light_color, (thorax_x - 1, thorax_y - 1), body_size // 4)
        
        # Abdomen
        abdomen_x = center - int(anim_offset)
        abdomen_y = center + body_size
        pygame.draw.ellipse(sprite, body_color,
                          (abdomen_x - body_size, abdomen_y - body_size // 2,
                           body_size * 2, body_size))
        pygame.draw.ellipse(sprite, light_color,
                          (abdomen_x - body_size + 2, abdomen_y - body_size // 2 + 1,
                           body_size, body_size // 2))
                           
        # Draw legs (6 legs)
        leg_color = dark_color
        for i in range(3):
            # Left legs
            leg_angle = 30 + i * 30 + int(anim_offset * 5)
            leg_start = (thorax_x - body_size // 2, thorax_y + i * 2 - 2)
            leg_end = (thorax_x - body_size, thorax_y + i * 3 + int(anim_offset * 2))
            pygame.draw.line(sprite, leg_color, leg_start, leg_end, 1)
            
            # Right legs
            leg_start = (thorax_x + body_size // 2, thorax_y + i * 2 - 2)
            leg_end = (thorax_x + body_size, thorax_y + i * 3 - int(anim_offset * 2))
            pygame.draw.line(sprite, leg_color, leg_start, leg_end, 1)
            
        # Draw antennae
        ant_start = (head_x, head_y - body_size // 3)
        pygame.draw.line(sprite, dark_color, ant_start, 
                        (head_x - 2, head_y - body_size), 1)
        pygame.draw.line(sprite, dark_color, ant_start, 
                        (head_x + 2, head_y - body_size), 1)
                        
        # State indicators
        if state == AntState.DIGGING:
            # Show digging animation
            pygame.draw.circle(sprite, (255, 200, 100), 
                             (head_x + body_size, head_y), 2)
        elif state == AntState.CARRYING:
            # Show carried item
            pygame.draw.circle(sprite, (255, 255, 255),
                             (head_x, head_y - body_size // 2 - 2), 2)
        elif state == AntState.ATTACKING:
            # Show attack indicator
            pygame.draw.circle(sprite, (255, 50, 50),
                             (head_x + body_size, head_y), 2)
                             
        return sprite
        
    def get_resource_sprite(self, resource_type: str, amount: int) -> pygame.Surface:
        """
        Get sprite for a resource drop.
        
        Args:
            resource_type: 'food' or 'water'
            amount: Amount of resource
            
        Returns:
            pygame.Surface with resource sprite
        """
        size = max(4, min(8, amount // 10))
        sprite = pygame.Surface((size, size), pygame.SRCALPHA)
        
        if resource_type == 'food':
            color = self.COLORS['food_base']
            pygame.draw.circle(sprite, color, (size // 2, size // 2), size // 2)
        elif resource_type == 'water':
            color = self.COLORS['water_base']
            pygame.draw.circle(sprite, color, (size // 2, size // 2), size // 2)
        elif resource_type == 'dirt':
            color = self.COLORS['dirt_base']
            pygame.draw.rect(sprite, color, (0, 0, size, size))
            
        return sprite
        
    def clear_cache(self) -> None:
        """Clear the sprite cache."""
        self._sprite_cache.clear()


# Global sprite generator instance
_sprite_generator: Optional[SpriteGenerator] = None


def get_sprite_generator(tile_size: int = 16) -> SpriteGenerator:
    """Get or create the global sprite generator."""
    global _sprite_generator
    if _sprite_generator is None or _sprite_generator.TILE_SIZE != tile_size:
        _sprite_generator = SpriteGenerator(tile_size)
    return _sprite_generator
