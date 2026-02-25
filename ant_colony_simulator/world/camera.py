"""
Camera Module - Viewport management for world navigation
"""

import pygame
from typing import Tuple, Optional
from core.config import get_config


class Camera:
    """
    Camera for viewport management.
    
    Handles scrolling the view when the mouse is near screen edges
    and converting between screen and world coordinates.
    
    Attributes:
        width: Viewport width in pixels
        height: Viewport height in pixels
        x: Camera X position in world pixels
        y: Camera Y position in world pixels
        zoom: Zoom level (1.0 = normal)
        scroll_speed: Pixels per second for scrolling
        edge_scroll_zone: Pixels from edge to trigger scrolling
    """
    
    # Tile size in pixels
    TILE_SIZE = 16
    
    def __init__(self, width: int, height: int):
        """
        Initialize the camera.
        
        Args:
            width: Viewport width in pixels
            height: Viewport height in pixels
        """
        self.width = width
        self.height = height
        self.x = 0.0  # World position in pixels
        self.y = 0.0
        self.zoom = 1.0
        
        # Get config values
        config = get_config()
        self.scroll_speed = config.camera_scroll_speed
        self.min_zoom = config.camera_zoom_min
        self.max_zoom = config.camera_zoom_max
        self.edge_scroll_zone = config.edge_scroll_zone
        self.edge_scroll_enabled = config.edge_scroll_enabled
        
        # Keyboard movement state
        self._keyboard_dx = 0.0
        self._keyboard_dy = 0.0
        
    def update(self, mouse_pos: Tuple[int, int], dt: float) -> None:
        """
        Update camera position based on mouse position.
        
        Args:
            mouse_pos: Current mouse position (screen coordinates)
            dt: Delta time in seconds
        """
        scroll_x = 0.0
        scroll_y = 0.0
        
        # Edge scrolling (mouse near screen edges)
        if self.edge_scroll_enabled:
            # Check horizontal scrolling
            if mouse_pos[0] < self.edge_scroll_zone:
                scroll_x = -self.scroll_speed
            elif mouse_pos[0] > self.width - self.edge_scroll_zone:
                scroll_x = self.scroll_speed
                
            # Check vertical scrolling
            if mouse_pos[1] < self.edge_scroll_zone:
                scroll_y = -self.scroll_speed
            elif mouse_pos[1] > self.height - self.edge_scroll_zone:
                scroll_y = self.scroll_speed
                
        # Apply movement
        self.x += (scroll_x + self._keyboard_dx) * dt / self.zoom
        self.y += (scroll_y + self._keyboard_dy) * dt / self.zoom
        
        # Reset keyboard movement (should be set each frame)
        self._keyboard_dx = 0.0
        self._keyboard_dy = 0.0
        
    def set_keyboard_movement(self, dx: float, dy: float) -> None:
        """
        Set keyboard-based movement for this frame.
        
        Args:
            dx: Horizontal movement speed (pixels/sec)
            dy: Vertical movement speed (pixels/sec)
        """
        self._keyboard_dx = dx
        self._keyboard_dy = dy
        
    def screen_to_world(self, screen_pos: Tuple[int, int]) -> Tuple[int, int]:
        """
        Convert screen coordinates to world tile coordinates.
        
        Args:
            screen_pos: Screen position in pixels
            
        Returns:
            World tile coordinates (tile_x, tile_y)
        """
        world_x = (screen_pos[0] + self.x) / (self.TILE_SIZE * self.zoom)
        world_y = (screen_pos[1] + self.y) / (self.TILE_SIZE * self.zoom)
        return (int(world_x), int(world_y))
    
    def world_to_screen(self, world_pos: Tuple[int, int]) -> Tuple[int, int]:
        """
        Convert world tile coordinates to screen coordinates.
        
        Args:
            world_pos: World tile position
            
        Returns:
            Screen position in pixels
        """
        screen_x = world_pos[0] * self.TILE_SIZE * self.zoom - self.x
        screen_y = world_pos[1] * self.TILE_SIZE * self.zoom - self.y
        return (int(screen_x), int(screen_y))
    
    def world_pixels_to_screen(self, world_x: float, world_y: float) -> Tuple[int, int]:
        """
        Convert world pixel coordinates to screen coordinates.
        
        Args:
            world_x: World X in pixels
            world_y: World Y in pixels
            
        Returns:
            Screen position in pixels
        """
        screen_x = world_x * self.zoom - self.x
        screen_y = world_y * self.zoom - self.y
        return (int(screen_x), int(screen_y))
    
    def get_visible_bounds(self) -> Tuple[int, int, int, int]:
        """
        Get the visible world area in tile coordinates.
        
        Returns:
            Tuple of (min_x, min_y, max_x, max_y) in tile coordinates
        """
        min_x = int(self.x / (self.TILE_SIZE * self.zoom))
        min_y = int(self.y / (self.TILE_SIZE * self.zoom))
        max_x = int((self.x + self.width) / (self.TILE_SIZE * self.zoom)) + 1
        max_y = int((self.y + self.height) / (self.TILE_SIZE * self.zoom)) + 1
        
        return (min_x, min_y, max_x, max_y)
    
    def get_visible_center(self) -> Tuple[int, int]:
        """
        Get the center of the visible area in world coordinates.
        
        Returns:
            Center position in tile coordinates
        """
        center_x = int((self.x + self.width / 2) / (self.TILE_SIZE * self.zoom))
        center_y = int((self.y + self.height / 2) / (self.TILE_SIZE * self.zoom))
        return (center_x, center_y)
    
    def set_position(self, world_x: int, world_y: int) -> None:
        """
        Set camera position to center on a world tile.
        
        Args:
            world_x: World X coordinate in tiles
            world_y: World Y coordinate in tiles
        """
        self.x = world_x * self.TILE_SIZE * self.zoom - self.width / 2
        self.y = world_y * self.TILE_SIZE * self.zoom - self.height / 2
        
    def move_to(self, world_x: int, world_y: int) -> None:
        """
        Move camera to center on a world position.
        
        Args:
            world_x: World X coordinate in tiles
            world_y: World Y coordinate in tiles
        """
        self.set_position(world_x, world_y)
        
    def move_by(self, dx: float, dy: float) -> None:
        """
        Move camera by a delta amount.
        
        Args:
            dx: X movement in pixels
            dy: Y movement in pixels
        """
        self.x += dx
        self.y += dy
        
    def zoom_in(self, factor: float = 1.2) -> None:
        """
        Zoom in by a factor.
        
        Args:
            factor: Zoom multiplier
        """
        new_zoom = self.zoom * factor
        if new_zoom <= self.max_zoom:
            # Get center of view in world coordinates before zoom
            center_world_x = (self.x + self.width / 2) / (self.TILE_SIZE * self.zoom)
            center_world_y = (self.y + self.height / 2) / (self.TILE_SIZE * self.zoom)
            
            self.zoom = new_zoom
            
            # Adjust position to keep center at same world position
            self.x = center_world_x * self.TILE_SIZE * self.zoom - self.width / 2
            self.y = center_world_y * self.TILE_SIZE * self.zoom - self.height / 2
            
    def zoom_out(self, factor: float = 1.2) -> None:
        """
        Zoom out by a factor.
        
        Args:
            factor: Zoom divisor
        """
        new_zoom = self.zoom / factor
        if new_zoom >= self.min_zoom:
            # Get center of view in world coordinates before zoom
            center_world_x = (self.x + self.width / 2) / (self.TILE_SIZE * self.zoom)
            center_world_y = (self.y + self.height / 2) / (self.TILE_SIZE * self.zoom)
            
            self.zoom = new_zoom
            
            # Adjust position to keep center at same world position
            self.x = center_world_x * self.TILE_SIZE * self.zoom - self.width / 2
            self.y = center_world_y * self.TILE_SIZE * self.zoom - self.height / 2
            
    def set_zoom(self, zoom: float) -> None:
        """
        Set zoom to a specific value.
        
        Args:
            zoom: Target zoom level
        """
        new_zoom = max(self.min_zoom, min(self.max_zoom, zoom))
        
        # Get center of view in world coordinates before zoom
        center_world_x = (self.x + self.width / 2) / (self.TILE_SIZE * self.zoom)
        center_world_y = (self.y + self.height / 2) / (self.TILE_SIZE * self.zoom)
        
        self.zoom = new_zoom
        
        # Adjust position to keep center at same world position
        self.x = center_world_x * self.TILE_SIZE * self.zoom - self.width / 2
        self.y = center_world_y * self.TILE_SIZE * self.zoom - self.height / 2
            
    @property
    def scaled_tile_size(self) -> int:
        """Get the current tile size after zoom."""
        return int(self.TILE_SIZE * self.zoom)
    
    @property
    def world_bounds(self) -> Tuple[float, float, float, float]:
        """Get camera bounds in world pixels."""
        return (self.x, self.y, self.x + self.width, self.y + self.height)
    
    def is_visible(self, world_x: int, world_y: int, margin: int = 1) -> bool:
        """
        Check if a world tile is visible.
        
        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            margin: Extra margin in tiles
            
        Returns:
            True if tile is visible
        """
        min_x, min_y, max_x, max_y = self.get_visible_bounds()
        return (min_x - margin <= world_x <= max_x + margin and
                min_y - margin <= world_y <= max_y + margin)
    
    def get_frustum_culling_bounds(self) -> Tuple[int, int, int, int]:
        """
        Get bounds for frustum culling with padding.
        
        Returns:
            Tuple of (min_x, min_y, max_x, max_y) with padding
        """
        min_x, min_y, max_x, max_y = self.get_visible_bounds()
        padding = 2  # Extra tiles for safety
        return (min_x - padding, min_y - padding, max_x + padding, max_y + padding)
