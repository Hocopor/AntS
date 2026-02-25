"""
Renderer Module - Main rendering system for the game
"""

import pygame
import math
import time
from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass

from world.tile import TileType
from world.camera import Camera
from ants.ant import AntType, AntState
from graphics.sprites import SpriteGenerator, get_sprite_generator
from graphics.animation import ParticleSystem, PheromoneRenderer


@dataclass
class RenderConfig:
    """Configuration for rendering."""
    show_grid: bool = False
    show_pheromones: bool = True
    show_paths: bool = False
    particle_quality: float = 1.0
    batch_size: int = 1000


class WorldRenderer:
    """Renders the game world with optimizations."""
    
    def __init__(self, tile_size: int = 16):
        """Initialize world renderer."""
        self.tile_size = tile_size
        self.sprite_gen = get_sprite_generator(tile_size)
        self.config = RenderConfig()
        
        # Cached surfaces for tile batches
        self._chunk_cache: Dict[Tuple[int, int, int], pygame.Surface] = {}
        self._cache_valid: Dict[Tuple[int, int, int], bool] = {}
        
        # Day/night overlay
        self._day_night_overlay: Optional[pygame.Surface] = None
        
        # Performance tracking
        self._render_time = 0.0
        self._tiles_rendered = 0
        
        # Sprite batch for efficient rendering
        self._sprite_batch: List[Tuple[pygame.Surface, Tuple[int, int]]] = []
        self._batch_enabled = True
        
    def render_world(self, screen: pygame.Surface, world, camera: Camera,
                    day_night_cycle=None, season_manager=None) -> None:
        """
        Render the visible world.
        
        Args:
            screen: Target surface
            world: World instance
            camera: Camera for viewport
            day_night_cycle: Optional day/night cycle for lighting
            season_manager: Optional season manager for seasonal effects
        """
        level = world.get_level(world.current_level)
        if not level:
            return
            
        # Get visible bounds
        min_x, min_y, max_x, max_y = camera.get_visible_bounds()
        tile_size = camera.scaled_tile_size
        
        # Get ambient color for day/night and season
        ambient_color = (255, 255, 255)
        ambient_alpha = 0
        
        # Season ambient takes precedence
        if season_manager:
            season_config = season_manager.season_config
            ambient_color = season_config.ambient_color
        
        if day_night_cycle:
            tod = day_night_cycle.time_of_day
            if tod.name == 'NIGHT':
                ambient_color = tuple(int(c * 0.4) for c in ambient_color)
                ambient_alpha = 100
            elif tod.name == 'DAWN':
                ambient_alpha = 30
            elif tod.name == 'DUSK':
                ambient_alpha = 50
        
        # Render tiles
        for world_y in range(min_y, max_y + 1):
            for world_x in range(min_x, max_x + 1):
                tile = level.get_tile(world_x, world_y)
                
                if tile:
                    screen_x, screen_y = camera.world_to_screen((world_x, world_y))
                    
                    # Get sprite for tile type
                    sprite = self.sprite_gen.get_tile_sprite(tile.type, 
                                                            hash((world_x, world_y)) % 10)
                    
                    # Scale sprite to match camera zoom
                    if tile_size != self.tile_size:
                        sprite = pygame.transform.scale(sprite, (tile_size, tile_size))
                    
                    # Apply season tint to surface tiles
                    if world.current_level == 0 and season_manager:
                        sprite = self._apply_season_tint(sprite, season_manager)
                        
                    screen.blit(sprite, (screen_x, screen_y))
                    
                    # Draw resource indicator
                    if tile.has_resource:
                        self._draw_resource_indicator(screen, tile, screen_x, screen_y, tile_size)
                        
                    # Draw hardness indicator for diggable tiles
                    if tile.is_diggable and tile.hardness > 0:
                        self._draw_hardness_indicator(screen, tile, screen_x, screen_y, tile_size)
        
        # Draw season-specific decorations
        if season_manager and world.current_level == 0:
            self._draw_season_decorations(screen, camera, season_manager, min_x, min_y, max_x, max_y)
        
        # Draw grid if enabled
        if self.config.show_grid:
            self._draw_grid(screen, camera, min_x, min_y, max_x, max_y)
            
        # Apply day/night overlay
        if ambient_alpha > 0:
            self._apply_day_night_overlay(screen, ambient_color, ambient_alpha)
    
    def _apply_season_tint(self, sprite: pygame.Surface, season_manager) -> pygame.Surface:
        """Apply seasonal color tint to sprite."""
        season_config = season_manager.season_config
        
        # Create a copy to modify
        tinted = sprite.copy()
        
        # Apply ground color tint
        overlay = pygame.Surface(sprite.get_size(), pygame.SRCALPHA)
        overlay.fill((*season_config.ground_color, 30))
        tinted.blit(overlay, (0, 0))
        
        return tinted
    
    def _draw_season_decorations(self, screen: pygame.Surface, camera: Camera,
                                  season_manager, min_x: int, min_y: int,
                                  max_x: int, max_y: int) -> None:
        """Draw season-specific decorations like flowers, leaves, snow."""
        import random
        
        season_config = season_manager.season_config
        tile_size = camera.scaled_tile_size
        
        # Draw decorations sparsely
        for world_y in range(min_y, max_y + 1):
            for world_x in range(min_x, max_x + 1):
                # Use hash for consistent decoration placement
                if hash((world_x, world_y)) % 20 != 0:
                    continue
                
                screen_x, screen_y = camera.world_to_screen((world_x, world_y))
                
                # Spring: flowers
                if season_config.has_flowers:
                    self._draw_flower(screen, screen_x, screen_y, tile_size, 
                                     season_config.foliage_colors)
                
                # Autumn: falling leaves
                elif season_manager.is_autumn:
                    self._draw_leaf(screen, screen_x, screen_y, tile_size,
                                   season_config.foliage_colors)
                
                # Winter: snow patches
                elif season_config.has_snow:
                    self._draw_snow_patch(screen, screen_x, screen_y, tile_size)
    
    def _draw_flower(self, screen: pygame.Surface, x: int, y: int, 
                     size: int, colors: list) -> None:
        """Draw a flower decoration."""
        import random
        
        color = random.choice(colors) if colors else (255, 200, 200)
        center_x = x + size // 2
        center_y = y + size // 2
        
        # Draw petals
        petal_size = max(2, size // 6)
        for angle in range(0, 360, 60):
            import math
            px = center_x + int(math.cos(math.radians(angle)) * petal_size)
            py = center_y + int(math.sin(math.radians(angle)) * petal_size)
            pygame.draw.circle(screen, color, (px, py), petal_size)
        
        # Draw center
        pygame.draw.circle(screen, (255, 255, 100), (center_x, center_y), petal_size // 2)
    
    def _draw_leaf(self, screen: pygame.Surface, x: int, y: int,
                   size: int, colors: list) -> None:
        """Draw a leaf decoration."""
        import random
        
        color = random.choice(colors) if colors else (200, 100, 50)
        center_x = x + size // 2
        center_y = y + size // 2
        
        # Draw simple leaf shape
        leaf_size = max(3, size // 4)
        pygame.draw.ellipse(screen, color, 
                           (center_x - leaf_size, center_y - leaf_size // 2,
                            leaf_size * 2, leaf_size))
    
    def _draw_snow_patch(self, screen: pygame.Surface, x: int, y: int, size: int) -> None:
        """Draw a snow patch decoration."""
        center_x = x + size // 2
        center_y = y + size // 2
        
        # Draw snow pile
        snow_size = max(3, size // 3)
        pygame.draw.circle(screen, (255, 255, 255), (center_x, center_y), snow_size)
        pygame.draw.circle(screen, (240, 248, 255), (center_x - 2, center_y - 1), snow_size - 1)
            
    def _draw_resource_indicator(self, screen: pygame.Surface, tile,
                                 x: int, y: int, size: int) -> None:
        """Draw resource indicator on tile."""
        if tile.type == TileType.FOOD:
            # Draw leaf/fruit icon
            center_x = x + size // 2
            center_y = y + size // 2
            radius = max(2, size // 4)
            pygame.draw.circle(screen, (255, 200, 100), (center_x, center_y), radius)
            pygame.draw.circle(screen, (200, 150, 50), (center_x, center_y), radius, 1)
            
        elif tile.type == TileType.WATER:
            # Draw water ripple
            center_x = x + size // 2
            center_y = y + size // 2
            radius = max(2, size // 3)
            pygame.draw.circle(screen, (100, 180, 255), (center_x, center_y), radius, 1)
            
    def _draw_hardness_indicator(self, screen: pygame.Surface, tile,
                                 x: int, y: int, size: int) -> None:
        """Draw cracks for damaged tiles."""
        if tile.hardness < 3:  # Show damage
            crack_color = (80, 50, 30)
            center_x = x + size // 2
            center_y = y + size // 2
            
            # Draw crack lines
            for i in range(3 - tile.hardness):
                start_x = x + (i * size // 3)
                start_y = y + size // 2
                end_x = start_x + size // 4
                end_y = y + size // 4 + (i * size // 4)
                pygame.draw.line(screen, crack_color, (start_x, start_y), (end_x, end_y), 1)
                
    def _draw_grid(self, screen: pygame.Surface, camera: Camera,
                   min_x: int, min_y: int, max_x: int, max_y: int) -> None:
        """Draw tile grid."""
        tile_size = camera.scaled_tile_size
        grid_color = (60, 60, 60)
        
        # Vertical lines
        for x in range(min_x, max_x + 2):
            screen_x, _ = camera.world_to_screen((x, 0))
            pygame.draw.line(screen, grid_color, 
                           (screen_x, 0), (screen_x, screen.get_height()))
        
        # Horizontal lines
        for y in range(min_y, max_y + 2):
            _, screen_y = camera.world_to_screen((0, y))
            pygame.draw.line(screen, grid_color,
                           (0, screen_y), (screen.get_width(), screen_y))
                           
    def _apply_day_night_overlay(self, screen: pygame.Surface,
                                  color: Tuple[int, int, int], alpha: int) -> None:
        """Apply day/night lighting overlay."""
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((*color, alpha))
        screen.blit(overlay, (0, 0))
        
    def invalidate_chunk(self, chunk_x: int, chunk_y: int, level: int) -> None:
        """Mark a chunk cache as invalid."""
        key = (chunk_x, chunk_y, level)
        self._cache_valid[key] = False
        
    def clear_cache(self) -> None:
        """Clear all caches."""
        self._chunk_cache.clear()
        self._cache_valid.clear()
        self.sprite_gen.clear_cache()


class AntRenderer:
    """Renders ants with animations."""
    
    # Animation frame counters per ant
    _frame_counters: Dict[int, int] = {}
    
    def __init__(self, tile_size: int = 16):
        """Initialize ant renderer."""
        self.tile_size = tile_size
        self.sprite_gen = get_sprite_generator(tile_size)
        
    def render_ants(self, screen: pygame.Surface, ants: list,
                   camera: Camera, current_level: int,
                   particle_system: Optional[ParticleSystem] = None,
                   color_override: Optional[Tuple[int, int, int]] = None) -> None:
        """
        Render all ants on current level.
        
        Args:
            screen: Target surface
            ants: List of ant objects
            camera: Camera for viewport
            current_level: Current visible level
            particle_system: Optional particle system for effects
            color_override: Optional color override for enemy colony ants
        """
        tile_size = camera.scaled_tile_size
        
        for ant in ants:
            if not ant.is_alive:
                continue
                
            # Only render ants on current level
            if ant.level != current_level:
                continue
                
            # Update frame counter
            ant_id = id(ant)
            if ant_id not in self._frame_counters:
                self._frame_counters[ant_id] = 0
            self._frame_counters[ant_id] += 1
            
            # Get screen position
            screen_x, screen_y = camera.world_to_screen((ant.x, ant.y))
            
            # Get animation frame
            frame = self._frame_counters[ant_id] // 5  # Slow down animation
            
            # Get direction for sprite
            direction = 0
            if ant.target:
                dx = ant.target[0] - ant.x
                dy = ant.target[1] - ant.y
                direction = math.degrees(math.atan2(dy, dx))
            
            # Get sprite
            sprite = self.sprite_gen.get_ant_sprite(ant.ant_type, ant.state, frame, direction)
            
            # Scale for camera zoom
            if tile_size != self.tile_size:
                scale = tile_size / self.tile_size
                new_size = int(sprite.get_width() * scale), int(sprite.get_height() * scale)
                sprite = pygame.transform.scale(sprite, new_size)
            
            # Apply color override for enemy colony ants
            if color_override:
                sprite = self._apply_color_override(sprite, color_override)
                
            # Center sprite on tile
            sprite_rect = sprite.get_rect(center=(screen_x + tile_size // 2,
                                                   screen_y + tile_size // 2))
            screen.blit(sprite, sprite_rect)
            
            # Draw carrying indicator
            if ant.is_carrying:
                self._draw_carried_item(screen, ant, screen_x, screen_y, tile_size)
                
            # Draw selection indicator if selected
            if hasattr(ant, 'selected') and ant.selected:
                self._draw_selection_indicator(screen, screen_x, screen_y, tile_size)
                
            # Emit particles for certain states
            if particle_system:
                self._emit_ant_particles(ant, screen_x + tile_size // 2,
                                        screen_y + tile_size // 2, particle_system)
    
    def _apply_color_override(self, sprite: pygame.Surface, 
                              color: Tuple[int, int, int]) -> pygame.Surface:
        """Apply color tint to sprite for enemy colony identification."""
        tinted = sprite.copy()
        overlay = pygame.Surface(sprite.get_size(), pygame.SRCALPHA)
        overlay.fill((*color, 80))
        tinted.blit(overlay, (0, 0))
        return tinted
                                        
    def _draw_carried_item(self, screen: pygame.Surface, ant,
                          x: int, y: int, size: int) -> None:
        """Draw item being carried by ant."""
        item_x = x + size // 2
        item_y = y + size // 4
        
        if ant.carrying == 'food':
            pygame.draw.circle(screen, (255, 200, 100), (item_x, item_y), max(2, size // 8))
        elif ant.carrying == 'water':
            pygame.draw.circle(screen, (100, 180, 255), (item_x, item_y), max(2, size // 8))
        elif ant.carrying == 'dirt':
            pygame.draw.rect(screen, (139, 90, 43),
                           (item_x - 2, item_y - 2, 4, 4))
                           
    def _draw_selection_indicator(self, screen: pygame.Surface,
                                  x: int, y: int, size: int) -> None:
        """Draw selection ring around ant."""
        center_x = x + size // 2
        center_y = y + size // 2
        radius = size // 2 + 2
        
        # Animated selection ring
        import time
        offset = int(math.sin(time.time() * 5) * 2)
        
        pygame.draw.circle(screen, (255, 255, 100), (center_x, center_y), radius + offset, 2)
        
    def _emit_ant_particles(self, ant, x: int, y: int,
                           particle_system: ParticleSystem) -> None:
        """Emit particles based on ant state."""
        # Only emit occasionally
        if hash(id(ant) + int(ant.x * 100)) % 10 != 0:
            return
            
        if ant.state == AntState.DIGGING:
            particle_system.emit_dig_particles(x, y, 1)
        elif ant.state == AntState.EATING:
            particle_system.emit_food_particles(x, y, 1)
        elif ant.state == AntState.DRINKING:
            particle_system.emit_water_particles(x, y, 1)
            
    def clear_frame_counters(self) -> None:
        """Clear frame counters for dead ants."""
        # This should be called periodically to clean up
        pass


class EnemyRenderer:
    """Renders enemy entities."""
    
    def __init__(self, tile_size: int = 16):
        """Initialize enemy renderer."""
        self.tile_size = tile_size
        
    def render_enemies(self, screen: pygame.Surface, enemies: list,
                      camera: Camera, particle_system: Optional[ParticleSystem] = None) -> None:
        """
        Render enemy entities.
        
        Args:
            screen: Target surface
            enemies: List of enemy objects
            camera: Camera for viewport
            particle_system: Optional particle system
        """
        tile_size = camera.scaled_tile_size
        
        for enemy in enemies:
            screen_x, screen_y = camera.world_to_screen((enemy.x, enemy.y))
            
            # Get enemy color based on type
            from entities.enemy import EnemyType
            if enemy.enemy_type == EnemyType.GRASSHOPPER:
                color = (50, 200, 50)
                size = max(4, tile_size // 2)
            elif enemy.enemy_type == EnemyType.CENTIPEDE:
                color = (200, 100, 0)
                size = max(5, tile_size // 2 + 2)
            else:  # Spider
                color = (50, 50, 50)
                size = max(6, tile_size // 2 + 4)
                
            # Draw enemy body
            center_x = int(screen_x + tile_size // 2)
            center_y = int(screen_y + tile_size // 2)
            
            pygame.draw.circle(screen, color, (center_x, center_y), size)
            
            # Draw details based on type
            if enemy.enemy_type == EnemyType.SPIDER:
                # Draw legs
                for angle in range(0, 360, 45):
                    leg_x = center_x + int(math.cos(math.radians(angle)) * size * 1.5)
                    leg_y = center_y + int(math.sin(math.radians(angle)) * size * 1.5)
                    pygame.draw.line(screen, (30, 30, 30), 
                                   (center_x, center_y), (leg_x, leg_y), 1)
            elif enemy.enemy_type == EnemyType.GRASSHOPPER:
                # Draw antennae
                pygame.draw.line(screen, (30, 150, 30),
                               (center_x - 2, center_y - size),
                               (center_x - 4, center_y - size - 4), 1)
                pygame.draw.line(screen, (30, 150, 30),
                               (center_x + 2, center_y - size),
                               (center_x + 4, center_y - size - 4), 1)
                               
            # Draw health bar if damaged
            if enemy.health < enemy.max_health:
                self._draw_health_bar(screen, enemy, screen_x, screen_y, tile_size)
                
    def _draw_health_bar(self, screen: pygame.Surface, enemy,
                        x: int, y: int, size: int) -> None:
        """Draw health bar above enemy."""
        bar_width = size
        bar_height = 3
        bar_x = x
        bar_y = y - 5
        
        health_ratio = enemy.health / enemy.max_health
        
        # Background
        pygame.draw.rect(screen, (100, 0, 0), (bar_x, bar_y, bar_width, bar_height))
        
        # Health fill
        pygame.draw.rect(screen, (0, 200, 0),
                        (bar_x, bar_y, int(bar_width * health_ratio), bar_height))


class PheromoneVisualizer:
    """Visualizes pheromone trails."""
    
    def __init__(self, tile_size: int = 16):
        """Initialize pheromone visualizer."""
        self.tile_size = tile_size
        self.pheromone_renderer = PheromoneRenderer(tile_size)
        
    def render_pheromones(self, screen: pygame.Surface, pheromone_grid,
                         camera: Camera, alpha_multiplier: float = 1.0) -> None:
        """
        Render pheromone trails.
        
        Args:
            screen: Target surface
            pheromone_grid: Pheromone grid to render
            camera: Camera for viewport
            alpha_multiplier: Multiplier for pheromone visibility
        """
        tile_size = camera.scaled_tile_size
        min_x, min_y, max_x, max_y = camera.get_visible_bounds()
        
        for key, pheromone in pheromone_grid.grid.items():
            x, y, ptype = key
            
            # Skip if outside visible area
            if not (min_x <= x <= max_x and min_y <= y <= max_y):
                continue
                
            # Skip weak pheromones
            if pheromone.strength < 0.05:
                continue
                
            screen_x, screen_y = camera.world_to_screen((x, y))
            
            # Get pheromone surface
            surf = self.pheromone_renderer.get_pheromone_surface(
                ptype, pheromone.strength * alpha_multiplier, tile_size
            )
            
            screen.blit(surf, (screen_x, screen_y))


class GameRenderer:
    """Main renderer that coordinates all rendering systems."""
    
    def __init__(self, screen_width: int, screen_height: int, tile_size: int = 16):
        """Initialize game renderer."""
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.tile_size = tile_size
        
        # Sub-renderers
        self.world_renderer = WorldRenderer(tile_size)
        self.ant_renderer = AntRenderer(tile_size)
        self.enemy_renderer = EnemyRenderer(tile_size)
        self.pheromone_visualizer = PheromoneVisualizer(tile_size)
        
        # Particle system
        self.particle_system = ParticleSystem(max_particles=500)
        
        # Render settings
        self.show_pheromones = True
        self.show_grid = False
        self.particle_quality = 1.0
        
        # Performance tracking
        self._render_time = 0.0
        
    def render_frame(self, screen: pygame.Surface, world, colony,
                    camera: Camera, day_night_cycle=None,
                    enemy_manager=None, season_manager=None,
                    enemy_colony_manager=None) -> None:
        """
        Render a complete frame with optimizations.
        
        Args:
            screen: Target surface
            world: World instance
            colony: Colony instance
            camera: Camera for viewport
            day_night_cycle: Optional day/night cycle
            enemy_manager: Optional enemy manager
            season_manager: Optional season manager for seasonal effects
            enemy_colony_manager: Optional enemy colony manager
        """
        import time
        start_time = time.perf_counter()
        
        # Get season-based background color
        bg_color = (10, 10, 15)
        if season_manager:
            season_config = season_manager.season_config
            # Blend background with season ambient
            bg_color = tuple(int(c * 0.3) for c in season_config.ambient_color)
        
        # Clear screen
        screen.fill(bg_color)
        
        # Get visible bounds for frustum culling
        visible_bounds = camera.get_frustum_culling_bounds()
        
        # Render world tiles with season effects
        self.world_renderer.config.show_grid = self.show_grid
        self.world_renderer.render_world(screen, world, camera, day_night_cycle, season_manager)
        
        # Render pheromones if enabled
        if self.show_pheromones and colony:
            level = world.current_level
            grid = colony.pheromone_manager.get_grid(level)
            self.pheromone_visualizer.render_pheromones(screen, grid, camera)
            
        # Render enemies with frustum culling
        if enemy_manager:
            visible_enemies = [
                e for e in enemy_manager.enemies
                if visible_bounds[0] <= e.x <= visible_bounds[2] and
                   visible_bounds[1] <= e.y <= visible_bounds[3]
            ]
            self.enemy_renderer.render_enemies(screen, visible_enemies,
                                               camera, self.particle_system)
            
        # Render player colony ants with frustum culling
        if colony:
            visible_ants = [
                ant for ant in colony.ant_manager.ants
                if ant.is_alive and ant.level == world.current_level and
                   visible_bounds[0] <= ant.x <= visible_bounds[2] and
                   visible_bounds[1] <= ant.y <= visible_bounds[3]
            ]
            self.ant_renderer.render_ants(screen, visible_ants,
                                          camera, world.current_level,
                                          self.particle_system)
        
        # Render enemy colony ants
        if enemy_colony_manager:
            for enemy_colony in enemy_colony_manager.colonies:
                if not enemy_colony.is_alive:
                    continue
                visible_enemy_ants = [
                    ant for ant in enemy_colony.ant_manager.ants
                    if ant.is_alive and ant.level == world.current_level and
                       visible_bounds[0] <= ant.x <= visible_bounds[2] and
                       visible_bounds[1] <= ant.y <= visible_bounds[3]
                ]
                # Render with enemy colony color
                self.ant_renderer.render_ants(screen, visible_enemy_ants,
                                              camera, world.current_level,
                                              self.particle_system,
                                              color_override=enemy_colony.colony_color)
        
        # Render weather effects (rain, snow)
        if season_manager:
            self._render_weather_effects(screen, season_manager, camera)
            
        # Render particles
        camera_offset = (camera.x, camera.y)
        self.particle_system.draw(screen, camera_offset)
        
        # Render dirt piles on surface
        if colony and world.current_level == 0:
            self._render_dirt_piles(screen, colony, camera)
        
        # Render building progress indicators
        if colony:
            self._render_building_progress(screen, colony, camera, world.current_level)
        
        # Apply season overlay
        if season_manager:
            self._apply_season_overlay(screen, season_manager)
        
        # Track performance
        self._render_time = time.perf_counter() - start_time
    
    def _render_weather_effects(self, screen: pygame.Surface, 
                                season_manager, camera: Camera) -> None:
        """Render weather effects like rain and snow."""
        import random
        
        for effect in season_manager.weather_effects:
            if effect.effect_type == 'rain':
                self._render_rain(screen, effect, camera)
            elif effect.effect_type == 'snow':
                self._render_snow(screen, effect, camera)
    
    def _render_rain(self, screen: pygame.Surface, effect, camera: Camera) -> None:
        """Render rain drops."""
        import random
        
        # Number of drops based on intensity
        num_drops = int(effect.intensity * 50)
        
        for _ in range(num_drops):
            x = random.randint(0, screen.get_width())
            y = random.randint(0, screen.get_height())
            length = int(5 + effect.intensity * 10)
            
            # Draw rain drop
            color = (100, 150, 255, 150)
            pygame.draw.line(screen, (100, 150, 255), 
                           (x, y), (x - 2, y + length), 1)
    
    def _render_snow(self, screen: pygame.Surface, effect, camera: Camera) -> None:
        """Render snow flakes."""
        import random
        
        # Number of flakes based on intensity
        num_flakes = int(effect.intensity * 30)
        
        for _ in range(num_flakes):
            x = random.randint(0, screen.get_width())
            y = random.randint(0, screen.get_height())
            size = random.randint(1, 3)
            
            # Draw snow flake
            pygame.draw.circle(screen, (255, 255, 255), (x, y), size)
    
    def _apply_season_overlay(self, screen: pygame.Surface, season_manager) -> None:
        """Apply seasonal color overlay."""
        season_config = season_manager.season_config
        
        # Create overlay with season ambient color
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        
        # Determine overlay alpha based on season
        alpha = 20
        if season_manager.is_winter:
            alpha = 40
        elif season_manager.is_summer:
            alpha = 15
        
        overlay.fill((*season_config.ambient_color, alpha))
        screen.blit(overlay, (0, 0))
        
    def update(self, dt: float) -> None:
        """Update rendering systems."""
        self.particle_system.update(dt)
        
    def emit_dig_particles(self, x: float, y: float) -> None:
        """Emit digging particles."""
        self.particle_system.emit_dig_particles(x, y, int(5 * self.particle_quality))
        
    def emit_attack_particles(self, x: float, y: float) -> None:
        """Emit attack particles."""
        self.particle_system.emit_attack_particles(x, y, int(8 * self.particle_quality))
        
    def emit_death_particles(self, x: float, y: float, color: Tuple[int, int, int]) -> None:
        """Emit death particles."""
        self.particle_system.emit_death_particles(x, y, color, int(15 * self.particle_quality))
        
    def clear_caches(self) -> None:
        """Clear all rendering caches."""
        self.world_renderer.clear_cache()
        self.pheromone_visualizer.pheromone_renderer.clear_cache()
        
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get rendering performance statistics."""
        return {
            'render_time_ms': self._render_time * 1000,
            'particle_count': len(self.particle_system.particles),
            'cache_size': len(self.world_renderer._chunk_cache),
        }
    
    def _render_dirt_piles(self, screen: pygame.Surface, colony, camera: Camera) -> None:
        """Render dirt piles on the surface."""
        dirt_manager = colony.dirt_manager
        if not dirt_manager:
            return
        
        surface_piles = dirt_manager.get_surface_piles()
        tile_size = camera.scaled_tile_size
        
        for dirt in surface_piles:
            screen_x, screen_y = camera.world_to_screen((int(dirt.x), int(dirt.y)))
            
            # Draw dirt pile as a small brown mound
            pile_height = min(dirt.amount * 3, 12)  # Max height based on amount
            pile_width = min(dirt.amount * 4 + 4, 16)
            
            # Draw mound shape
            color = (101, 67, 33)  # Dark brown
            center_x = screen_x + tile_size // 2
            base_y = screen_y + tile_size
            
            # Draw pile as stacked ovals
            for i in range(min(dirt.amount, 3)):
                y_offset = i * 3
                height = pile_height - i * 2
                width = pile_width - i * 2
                if height > 0 and width > 0:
                    rect = pygame.Rect(
                        center_x - width // 2,
                        base_y - y_offset - height,
                        width,
                        height
                    )
                    # Lighter color for top layers
                    layer_color = (
                        min(255, color[0] + i * 20),
                        min(255, color[1] + i * 15),
                        min(255, color[2] + i * 10)
                    )
                    pygame.draw.ellipse(screen, layer_color, rect)
    
    def _render_building_progress(self, screen: pygame.Surface, colony, 
                                   camera: Camera, current_level: int) -> None:
        """Render building progress indicators for active construction."""
        building_system = colony.building_system
        if not building_system or not building_system.plans:
            return
        
        tile_size = camera.scaled_tile_size
        
        for plan in building_system.plans:
            if not plan.room:
                continue
            
            room = plan.room
            if room.level != current_level:
                continue
            
            # Draw room outline
            progress = plan.progress
            x, y = camera.world_to_screen((room.x, room.y))
            width = room.width * tile_size
            height = room.height * tile_size
            
            # Draw dashed border for construction zone
            border_color = (255, 200, 100, 128)  # Orange, semi-transparent
            pygame.draw.rect(screen, border_color, (x, y, width, height), 2)
            
            # Draw progress bar at bottom of room
            bar_height = 4
            bar_y = y + height + 2
            pygame.draw.rect(screen, (50, 50, 50), (x, bar_y, width, bar_height))
            pygame.draw.rect(screen, (100, 200, 100), (x, bar_y, int(width * progress), bar_height))
            
            # Draw pending task markers
            for task in plan.tasks:
                if task.is_complete:
                    continue
                task_x, task_y = camera.world_to_screen((task.x, task.y))
                # Draw small indicator
                pygame.draw.circle(screen, (255, 150, 50), 
                                 (task_x + tile_size // 2, task_y + tile_size // 2), 
                                 max(2, tile_size // 6))
