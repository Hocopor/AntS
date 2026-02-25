"""
UI Module - User interface components for the game
"""

import pygame
import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Callable, Any
from enum import Enum, auto


class UIAlignment(Enum):
    """UI element alignment."""
    TOP_LEFT = auto()
    TOP_CENTER = auto()
    TOP_RIGHT = auto()
    CENTER_LEFT = auto()
    CENTER = auto()
    CENTER_RIGHT = auto()
    BOTTOM_LEFT = auto()
    BOTTOM_CENTER = auto()
    BOTTOM_RIGHT = auto()


@dataclass
class UIElement:
    """Base UI element."""
    x: int
    y: int
    width: int
    height: int
    visible: bool = True
    enabled: bool = True
    
    def contains(self, mx: int, my: int) -> bool:
        """Check if point is inside element."""
        return (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height)
                
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the element."""
        pass
        
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click. Returns True if consumed."""
        return False


@dataclass
class Panel(UIElement):
    """A panel container for UI elements."""
    title: str = ""
    color: Tuple[int, int, int] = (40, 40, 50)
    border_color: Tuple[int, int, int] = (80, 80, 100)
    alpha: int = 200
    elements: List[UIElement] = field(default_factory=list)
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the panel."""
        if not self.visible:
            return
            
        # Create panel surface
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        surf.fill((*self.color, self.alpha))
        
        # Draw border
        pygame.draw.rect(surf, self.border_color, 
                        (0, 0, self.width, self.height), 2)
        
        # Draw title if present
        if self.title:
            font = pygame.font.Font(None, 24)
            title_surf = font.render(self.title, True, (220, 220, 220))
            surf.blit(title_surf, (10, 5))
            
            # Title underline
            pygame.draw.line(surf, self.border_color,
                           (5, 25), (self.width - 5, 25), 1)
        
        screen.blit(surf, (self.x, self.y))
        
        # Draw child elements
        for element in self.elements:
            element.draw(screen)


@dataclass
class Button(UIElement):
    """A clickable button."""
    text: str = ""
    callback: Optional[Callable] = None
    color: Tuple[int, int, int] = (60, 60, 80)
    hover_color: Tuple[int, int, int] = (80, 80, 100)
    text_color: Tuple[int, int, int] = (220, 220, 220)
    is_hovered: bool = False
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the button."""
        if not self.visible:
            return
            
        color = self.hover_color if self.is_hovered else self.color
        
        # Draw button background
        pygame.draw.rect(screen, color, 
                        (self.x, self.y, self.width, self.height))
        pygame.draw.rect(screen, (100, 100, 120),
                        (self.x, self.y, self.width, self.height), 1)
        
        # Draw text
        if self.text:
            font = pygame.font.Font(None, 20)
            text_surf = font.render(self.text, True, self.text_color)
            text_rect = text_surf.get_rect(center=(self.x + self.width // 2,
                                                    self.y + self.height // 2))
            screen.blit(text_surf, text_rect)
            
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click."""
        if self.contains(mx, my) and self.enabled and self.callback:
            self.callback()
            return True
        return False
        
    def update_hover(self, mx: int, my: int) -> None:
        """Update hover state."""
        self.is_hovered = self.contains(mx, my) and self.enabled


@dataclass
class Label(UIElement):
    """A text label."""
    text: str = ""
    color: Tuple[int, int, int] = (220, 220, 220)
    font_size: int = 20
    width: int = 200
    height: int = 20
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the label."""
        if not self.visible:
            return
            
        font = pygame.font.Font(None, self.font_size)
        text_surf = font.render(self.text, True, self.color)
        screen.blit(text_surf, (self.x, self.y))


@dataclass
class ProgressBar(UIElement):
    """A progress bar."""
    value: float = 0.0
    max_value: float = 100.0
    bg_color: Tuple[int, int, int] = (30, 30, 40)
    fill_color: Tuple[int, int, int] = (100, 200, 100)
    border_color: Tuple[int, int, int] = (80, 80, 100)
    show_text: bool = True
    label: str = ""
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the progress bar."""
        if not self.visible:
            return
        
        # Draw label if present
        if self.label:
            font = pygame.font.Font(None, 14)
            text_surf = font.render(self.label, True, (180, 180, 180))
            screen.blit(text_surf, (self.x, self.y - 14))
        
        # Background
        pygame.draw.rect(screen, self.bg_color,
                        (self.x, self.y, self.width, self.height))
        
        # Fill
        fill_width = int((self.value / self.max_value) * self.width)
        if fill_width > 0:
            pygame.draw.rect(screen, self.fill_color,
                           (self.x, self.y, fill_width, self.height))
        
        # Border
        pygame.draw.rect(screen, self.border_color,
                        (self.x, self.y, self.width, self.height), 1)
        
        # Text
        if self.show_text:
            font = pygame.font.Font(None, 14)
            percentage = int((self.value / self.max_value) * 100)
            text_surf = font.render(f"{percentage}%", True, (255, 255, 255))
            text_rect = text_surf.get_rect(center=(self.x + self.width // 2,
                                                    self.y + self.height // 2))
            screen.blit(text_surf, text_rect)


@dataclass
class StatDisplay(UIElement):
    """Displays a stat with icon and value."""
    label: str = ""
    value: Any = 0
    icon_color: Tuple[int, int, int] = (200, 200, 200)
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the stat display."""
        if not self.visible:
            return
            
        # Draw icon circle
        pygame.draw.circle(screen, self.icon_color,
                          (self.x + 8, self.y + 8), 6)
        
        # Draw label and value
        font = pygame.font.Font(None, 18)
        text = f"{self.label}: {self.value}"
        text_surf = font.render(text, True, (220, 220, 220))
        screen.blit(text_surf, (self.x + 20, self.y + 2))


class MiniMap:
    """Mini-map showing world overview."""
    
    def __init__(self, x: int, y: int, width: int, height: int,
                 world_width: int, world_height: int):
        """
        Initialize mini-map.
        
        Args:
            x, y: Screen position
            width, height: Mini-map size in pixels
            world_width, world_height: World size in tiles
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.world_width = world_width
        self.world_height = world_height
        
        # Scale factors
        self.scale_x = width / world_width
        self.scale_y = height / world_height
        
        # Colors
        self.bg_color = (20, 20, 30)
        self.border_color = (80, 80, 100)
        
        # Viewport indicator
        self.viewport_rect = pygame.Rect(0, 0, 0, 0)
        
        # Points of interest - lists for different entity types
        self.ants: List[Tuple[int, int, Tuple[int, int, int]]] = []
        self.food: List[Tuple[int, int]] = []
        self.water: List[Tuple[int, int]] = []
        self.enemies: List[Tuple[int, int, Tuple[int, int, int]]] = []
        self.enemy_colonies: List[Tuple[int, int, Tuple[int, int, int]]] = []
        self.rooms: List[Tuple[int, int]] = []
        self.pois: List[Tuple[int, int, Tuple[int, int, int]]] = []
        
    def world_to_minimap(self, world_x: int, world_y: int) -> Tuple[int, int]:
        """Convert world coordinates to mini-map coordinates."""
        mm_x = int((world_x + self.world_width // 2) * self.scale_x)
        mm_y = int((world_y + self.world_height // 2) * self.scale_y)
        return (self.x + mm_x, self.y + mm_y)
        
    def set_viewport(self, world_x: int, world_y: int, 
                     view_width: int, view_height: int) -> None:
        """Set the visible viewport rectangle."""
        mm_x, mm_y = self.world_to_minimap(world_x, world_y)
        mm_w = int(view_width * self.scale_x)
        mm_h = int(view_height * self.scale_y)
        self.viewport_rect = pygame.Rect(mm_x, mm_y, mm_w, mm_h)
        
    def add_ant(self, world_x: int, world_y: int, 
                ant_type: str = "worker") -> None:
        """Add an ant to the mini-map."""
        # Different colors for different ant types
        colors = {
            "worker": (139, 90, 43),    # Brown
            "soldier": (178, 34, 34),   # Red
            "nurse": (255, 182, 193),    # Pink
            "queen": (255, 215, 0),     # Gold
        }
        color = colors.get(ant_type, (200, 200, 200))
        self.ants.append((world_x, world_y, color))
        
    def add_food(self, world_x: int, world_y: int) -> None:
        """Add food source to the mini-map."""
        self.food.append((world_x, world_y))
        
    def add_water(self, world_x: int, world_y: int) -> None:
        """Add water source to the mini-map."""
        self.water.append((world_x, world_y))
        
    def add_enemy(self, world_x: int, world_y: int, 
                  enemy_type: str = "enemy") -> None:
        """Add enemy to the mini-map."""
        color = (255, 50, 50)  # Red for enemies
        self.enemies.append((world_x, world_y, color))
        
    def add_enemy_colony(self, world_x: int, world_y: int) -> None:
        """Add enemy colony to the mini-map."""
        color = (200, 0, 0)  # Dark red for colonies
        self.enemy_colonies.append((world_x, world_y, color))
        
    def add_room(self, world_x: int, world_y: int) -> None:
        """Add room to the mini-map."""
        self.rooms.append((world_x, world_y))
        
    def clear_ants(self) -> None:
        """Clear all ants from mini-map."""
        self.ants.clear()
        
    def clear_all(self) -> None:
        """Clear all entities from mini-map."""
        self.ants.clear()
        self.food.clear()
        self.water.clear()
        self.enemies.clear()
        self.enemy_colonies.clear()
        self.rooms.clear()
        
    # POI (Points of Interest) methods
    def add_poi(self, world_x: int, world_y: int, 
                color: Tuple[int, int, int] = (255, 255, 255)) -> None:
        """Add a point of interest to the mini-map."""
        self.pois.append((world_x, world_y, color))
        
    def clear_poi(self) -> None:
        """Clear all points of interest."""
        self.pois.clear()
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the mini-map."""
        # Background
        pygame.draw.rect(screen, self.bg_color,
                        (self.x, self.y, self.width, self.height))
        
        # Draw rooms (green squares)
        for wx, wy in self.rooms:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, (50, 150, 50), (mx, my), 3)
        
        # Draw food (orange dots)
        for wx, wy in self.food:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, (255, 165, 0), (mx, my), 2)
        
        # Draw water (blue dots)
        for wx, wy in self.water:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, (30, 144, 255), (mx, my), 2)
        
        # Draw enemy colonies (red squares)
        for wx, wy, color in self.enemy_colonies:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, color, (mx, my), 4)
        
        # Draw enemies (red dots)
        for wx, wy, color in self.enemies:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, color, (mx, my), 2)
        
        # Draw ants (colored dots)
        for wx, wy, color in self.ants:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, color, (mx, my), 1)
        
        # Draw POIs (points of interest)
        for wx, wy, color in self.pois:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, color, (mx, my), 4)
        
        # Draw viewport rectangle
        if self.viewport_rect.width > 0:
            pygame.draw.rect(screen, (255, 255, 255), self.viewport_rect, 1)
        
        # Border
        pygame.draw.rect(screen, self.border_color,
                        (self.x, self.y, self.width, self.height), 2)
        
        # Legend
        font = pygame.font.Font(None, 10)
        legend_y = self.y + self.height + 2
        legends = [
            ((255, 215, 0), "Моя колония"),
            ((50, 150, 50), "Комнаты"),
            ((255, 165, 0), "Еда"),
            ((30, 144, 255), "Вода"),
            ((200, 0, 0), "Враг"),
        ]
        legend_x = self.x
        for i, (color, label) in enumerate(legends):
            pygame.draw.circle(screen, color, (legend_x + 4, legend_y + 4), 3)
            text = font.render(label, True, (150, 150, 150))
            screen.blit(text, (legend_x + 10, legend_y))
            legend_x += 60


class ToolBar:
    """Toolbar for building and actions."""
    
    def __init__(self, x: int, y: int, width: int, button_size: int = 40):
        """
        Initialize toolbar.
        
        Args:
            x, y: Screen position
            width: Toolbar width
            button_size: Size of each button
        """
        self.x = x
        self.y = y
        self.width = width
        self.button_size = button_size
        self.buttons: List[Button] = []
        self.selected_index: int = -1
        
        # Colors
        self.bg_color = (40, 40, 50)
        self.border_color = (80, 80, 100)
        
    def add_button(self, text: str, callback: Callable,
                   color: Tuple[int, int, int] = (60, 60, 80)) -> int:
        """
        Add a button to the toolbar.
        
        Returns:
            Button index
        """
        index = len(self.buttons)
        btn_x = self.x + 5 + (index % (self.width // (self.button_size + 5))) * (self.button_size + 5)
        btn_y = self.y + 5 + (index // (self.width // (self.button_size + 5))) * (self.button_size + 5)
        
        button = Button(
            x=btn_x, y=btn_y,
            width=self.button_size, height=self.button_size,
            text=text, callback=callback, color=color
        )
        self.buttons.append(button)
        return index
        
    def set_selected(self, index: int) -> None:
        """Set the selected button."""
        self.selected_index = index
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the toolbar."""
        # Calculate height based on buttons
        buttons_per_row = self.width // (self.button_size + 5)
        rows = (len(self.buttons) + buttons_per_row - 1) // buttons_per_row
        height = 10 + rows * (self.button_size + 5)
        
        # Background
        pygame.draw.rect(screen, self.bg_color,
                        (self.x, self.y, self.width, height))
        pygame.draw.rect(screen, self.border_color,
                        (self.x, self.y, self.width, height), 2)
        
        # Draw buttons
        for i, button in enumerate(self.buttons):
            # Highlight selected
            if i == self.selected_index:
                pygame.draw.rect(screen, (255, 200, 100),
                               (button.x - 2, button.y - 2,
                                button.width + 4, button.height + 4), 2)
            button.draw(screen)
            
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click."""
        for i, button in enumerate(self.buttons):
            if button.handle_click(mx, my):
                self.selected_index = i
                return True
        return False
        
    def update_hover(self, mx: int, my: int) -> None:
        """Update hover state for all buttons."""
        for button in self.buttons:
            button.update_hover(mx, my)


class ContextMenu:
    """Context menu for right-click actions."""
    
    def __init__(self):
        """Initialize context menu."""
        self.visible = False
        self.x = 0
        self.y = 0
        self.items: List[Tuple[str, Callable]] = []
        self.width = 150
        self.item_height = 25
        
        # Colors
        self.bg_color = (50, 50, 60)
        self.border_color = (80, 80, 100)
        self.hover_color = (70, 70, 90)
        self.hovered_index = -1
        
    def show(self, x: int, y: int, items: List[Tuple[str, Callable]]) -> None:
        """Show the context menu at position."""
        self.x = x
        self.y = y
        self.items = items
        self.visible = True
        self.hovered_index = -1
        
    def hide(self) -> None:
        """Hide the context menu."""
        self.visible = False
        self.items.clear()
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the context menu."""
        if not self.visible:
            return
            
        height = len(self.items) * self.item_height + 4
        
        # Background
        pygame.draw.rect(screen, self.bg_color,
                        (self.x, self.y, self.width, height))
        pygame.draw.rect(screen, self.border_color,
                        (self.x, self.y, self.width, height), 1)
        
        # Items
        font = pygame.font.Font(None, 20)
        for i, (text, _) in enumerate(self.items):
            item_y = self.y + 2 + i * self.item_height
            
            # Hover highlight
            if i == self.hovered_index:
                pygame.draw.rect(screen, self.hover_color,
                               (self.x + 1, item_y, self.width - 2, self.item_height))
            
            # Text
            text_surf = font.render(text, True, (220, 220, 220))
            screen.blit(text_surf, (self.x + 10, item_y + 5))
            
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click."""
        if not self.visible:
            return False
            
        # Check if click is inside menu
        if not (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + len(self.items) * self.item_height + 4):
            self.hide()
            return False
            
        # Check which item was clicked
        for i, (_, callback) in enumerate(self.items):
            item_y = self.y + 2 + i * self.item_height
            if item_y <= my <= item_y + self.item_height:
                callback()
                self.hide()
                return True
                
        return False
        
    def update_hover(self, mx: int, my: int) -> None:
        """Update hover state."""
        if not self.visible:
            return
            
        if (self.x <= mx <= self.x + self.width and
            self.y <= my <= self.y + len(self.items) * self.item_height + 4):
            self.hovered_index = (my - self.y - 2) // self.item_height
        else:
            self.hovered_index = -1


class LevelSelector:
    """Widget for switching between underground levels."""
    
    def __init__(self, x: int, y: int, num_levels: int = 5):
        """
        Initialize level selector.
        
        Args:
            x, y: Screen position
            num_levels: Maximum number of levels
        """
        self.x = x
        self.y = y
        self.num_levels = num_levels
        self.current_level = 0
        self.button_size = 30
        
        # Colors
        self.bg_color = (40, 40, 50)
        self.button_color = (60, 60, 80)
        self.active_color = (100, 150, 100)
        self.border_color = (80, 80, 100)
        
        # Callback
        self.on_level_change: Optional[Callable[[int], None]] = None
        
    def set_level(self, level: int) -> None:
        """Set the current level."""
        self.current_level = max(0, min(level, self.num_levels - 1))
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the level selector."""
        # Background
        height = self.num_levels * self.button_size + 10
        pygame.draw.rect(screen, self.bg_color,
                        (self.x, self.y, self.button_size + 10, height))
        pygame.draw.rect(screen, self.border_color,
                        (self.x, self.y, self.button_size + 10, height), 2)
        
        # Level buttons
        font = pygame.font.Font(None, 20)
        for i in range(self.num_levels):
            btn_y = self.y + 5 + i * self.button_size
            
            # Button background
            color = self.active_color if i == self.current_level else self.button_color
            pygame.draw.rect(screen, color,
                           (self.x + 5, btn_y, self.button_size, self.button_size - 2))
            pygame.draw.rect(screen, self.border_color,
                           (self.x + 5, btn_y, self.button_size, self.button_size - 2), 1)
            
            # Level label
            label = "S" if i == 0 else str(i)
            text_surf = font.render(label, True, (220, 220, 220))
            text_rect = text_surf.get_rect(center=(self.x + 5 + self.button_size // 2,
                                                    btn_y + (self.button_size - 2) // 2))
            screen.blit(text_surf, text_rect)
            
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click."""
        for i in range(self.num_levels):
            btn_y = self.y + 5 + i * self.button_size
            if (self.x + 5 <= mx <= self.x + 5 + self.button_size and
                btn_y <= my <= btn_y + self.button_size - 2):
                self.set_level(i)
                if self.on_level_change:
                    self.on_level_change(i)
                return True
        return False


class SettingsPanel(Panel):
    """Panel for game settings."""
    
    def __init__(self, x: int, y: int, width: int, height: int):
        """Initialize settings panel."""
        super().__init__(x=x, y=y, width=width, height=height, title="Настройки")
        
        # Settings values
        self.simulation_speed = 1.0
        self.show_pheromones = True
        self.show_grid = False
        self.particle_quality = 1.0  # 0.5 = low, 1.0 = medium, 2.0 = high
        
        # Create UI elements
        self._create_elements()
        
    def _create_elements(self) -> None:
        """Create settings UI elements."""
        y_offset = 35
        
        # Simulation speed slider
        self.speed_label = Label(x=self.x + 10, y=self.y + y_offset,
                                 text="Скорость симуляции: 1.0x")
        y_offset += 25
        
        self.speed_bar = ProgressBar(x=self.x + 10, y=self.y + y_offset,
                                     width=self.width - 20, height=15,
                                     value=50, max_value=100)
        y_offset += 25
        
        # Checkboxes (simulated with buttons)
        self.pheromone_btn = Button(
            x=self.x + 10, y=self.y + y_offset,
            width=self.width - 20, height=25,
            text="[X] Показать феромоны",
            color=(60, 100, 60)
        )
        y_offset += 30
        
        self.grid_btn = Button(
            x=self.x + 10, y=self.y + y_offset,
            width=self.width - 20, height=25,
            text="[ ] Показать сетку",
            color=(60, 60, 80)
        )
        y_offset += 35
        
        # Quality label
        self.quality_label = Label(x=self.x + 10, y=self.y + y_offset,
                                   text="Качество частиц: Среднее")
                                    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the settings panel."""
        super().draw(screen)
        
        # Draw elements
        self.speed_label.draw(screen)
        self.speed_bar.draw(screen)
        self.pheromone_btn.draw(screen)
        self.grid_btn.draw(screen)
        self.quality_label.draw(screen)
        
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click."""
        if self.pheromone_btn.handle_click(mx, my):
            self.show_pheromones = not self.show_pheromones
            self.pheromone_btn.text = f"[{'X' if self.show_pheromones else ' '}] Показать феромоны"
            self.pheromone_btn.color = (60, 100, 60) if self.show_pheromones else (60, 60, 80)
            return True
            
        if self.grid_btn.handle_click(mx, my):
            self.show_grid = not self.show_grid
            self.grid_btn.text = f"[{'X' if self.show_grid else ' '}] Показать сетку"
            self.grid_btn.color = (60, 100, 60) if self.show_grid else (60, 60, 80)
            return True
            
        return False


class SelectionInfo:
    """Shows information about selected entity."""
    
    def __init__(self, x: int, y: int, width: int):
        """Initialize selection info panel."""
        self.x = x
        self.y = y
        self.width = width
        self.visible = False
        
        # Selected entity info
        self.entity_type = ""
        self.entity_data: Dict[str, Any] = {}
        
        # Colors
        self.bg_color = (40, 40, 50, 200)
        self.border_color = (80, 80, 100)
        
    def show_entity(self, entity_type: str, data: Dict[str, Any]) -> None:
        """Show info for an entity."""
        self.entity_type = entity_type
        self.entity_data = data
        self.visible = True
        
    def hide(self) -> None:
        """Hide the panel."""
        self.visible = False
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the selection info."""
        if not self.visible:
            return
            
        # Calculate height based on data
        height = 60 + len(self.entity_data) * 20
        
        # Background
        surf = pygame.Surface((self.width, height), pygame.SRCALPHA)
        surf.fill(self.bg_color)
        pygame.draw.rect(surf, self.border_color, (0, 0, self.width, height), 2)
        screen.blit(surf, (self.x, self.y))
        
        # Title
        font_title = pygame.font.Font(None, 24)
        title_surf = font_title.render(self.entity_type, True, (255, 220, 100))
        screen.blit(title_surf, (self.x + 10, self.y + 10))
        
        # Data
        font = pygame.font.Font(None, 18)
        y_offset = 40
        for key, value in self.entity_data.items():
            text = f"{key}: {value}"
            text_surf = font.render(text, True, (220, 220, 220))
            screen.blit(text_surf, (self.x + 10, self.y + y_offset))
            y_offset += 20


class AntInfoPanel:
    """Detailed information panel for selected ant."""
    
    def __init__(self, x: int, y: int, width: int = 250):
        """
        Initialize ant info panel.
        
        Args:
            x, y: Screen position
            width: Panel width
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = 280
        self.visible = False
        
        # Ant data
        self.ant_data: Dict[str, Any] = {}
        
        # Colors
        self.bg_color = (30, 30, 40, 230)
        self.border_color = (100, 100, 120)
        self.title_color = (255, 220, 100)
        
        # Progress bars
        self.health_bar = ProgressBar(x=x + 10, y=0, width=width - 20, height=15,
                                       value=100, max_value=100, 
                                       fill_color=(100, 200, 100), label="Здоровье")
        self.hunger_bar = ProgressBar(x=x + 10, y=0, width=width - 20, height=15,
                                      value=100, max_value=100,
                                      fill_color=(255, 165, 0), label="Голод")
        self.thirst_bar = ProgressBar(x=x + 10, y=0, width=width - 20, height=15,
                                      value=100, max_value=100,
                                      fill_color=(30, 144, 255), label="Жажда")
        self.energy_bar = ProgressBar(x=x + 10, y=0, width=width - 20, height=15,
                                      value=100, max_value=100,
                                      fill_color=(200, 150, 50), label="Энергия")
        
    def set_ant(self, ant) -> None:
        """Set the ant to display information for."""
        if ant is None:
            self.visible = False
            return
            
        self.visible = True
        
        # Get ant type name in Russian
        type_names = {
            "WORKER": "Рабочий",
            "SOLDIER": "Солдат",
            "NURSE": "Нянька",
            "QUEEN": "Матка",
        }
        ant_type = type_names.get(ant.ant_type.name, ant.ant_type.name)
        
        # Get state name in Russian
        state_names = {
            "IDLE": "Отдых",
            "MOVING": "Движение",
            "FORAGING": "Поиск еды",
            "RETURNING": "Возвращение",
            "DIGGING": "Копание",
            "FIGHTING": "Бой",
            "EATING": "Еда",
            "DRINKING": "Питьё",
            "CARING": "Уход за потомством",
            "GUARDING": "Охрана",
            "FOLLOWING": "Следование",
        }
        state = state_names.get(ant.state.name, ant.state.name)
        
        # Get task name
        task = ant.current_task.name if hasattr(ant, 'current_task') else "Нет"
        
        # Level name
        level_name = "Поверхность" if ant.level == 0 else f"Уровень {ant.level}"
        
        self.ant_data = {
            'type': ant_type,
            'state': state,
            'task': task,
            'level': level_name,
            'position': f"({int(ant.x)}, {int(ant.y)})",
            'health': ant.health,
            'max_health': ant.max_health,
            'hunger': ant.hunger,
            'thirst': ant.thirst,
            'energy': ant.energy,
            'is_carrying': ant.is_carrying,
            'carrying': ant.carrying if ant.is_carrying else None,
        }
        
        # Update progress bars
        self.health_bar.value = ant.health
        self.health_bar.max_value = ant.max_health
        self.hunger_bar.value = ant.hunger
        self.thirst_bar.value = ant.thirst
        self.energy_bar.value = ant.energy
        
    def hide(self) -> None:
        """Hide the panel."""
        self.visible = False
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the ant info panel."""
        if not self.visible:
            return
        
        # Background
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        surf.fill(self.bg_color)
        pygame.draw.rect(surf, self.border_color, (0, 0, self.width, self.height), 2)
        screen.blit(surf, (self.x, self.y))
        
        font_title = pygame.font.Font(None, 22)
        font_label = pygame.font.Font(None, 16)
        font_value = pygame.font.Font(None, 18)
        
        # Title
        title_text = f"Муравей: {self.ant_data.get('type', '')}"
        title_surf = font_title.render(title_text, True, self.title_color)
        screen.blit(title_surf, (self.x + 10, self.y + 8))
        
        # Divider
        pygame.draw.line(screen, self.border_color, 
                        (self.x + 5, self.y + 30), (self.x + self.width - 5, self.y + 30), 1)
        
        # Status info
        y_offset = 40
        
        # State
        state_text = f"Состояние: {self.ant_data.get('state', '')}"
        state_surf = font_value.render(state_text, True, (220, 220, 220))
        screen.blit(state_surf, (self.x + 10, self.y + y_offset))
        y_offset += 20
        
        # Task
        task_text = f"Задача: {self.ant_data.get('task', '')}"
        task_surf = font_value.render(task_text, True, (200, 200, 200))
        screen.blit(task_surf, (self.x + 10, self.y + y_offset))
        y_offset += 20
        
        # Level
        level_text = f"Локация: {self.ant_data.get('level', '')}"
        level_surf = font_value.render(level_text, True, (180, 180, 180))
        screen.blit(level_surf, (self.x + 10, self.y + y_offset))
        y_offset += 20
        
        # Position
        pos_text = f"Позиция: {self.ant_data.get('position', '')}"
        pos_surf = font_value.render(pos_text, True, (180, 180, 180))
        screen.blit(pos_surf, (self.x + 10, self.y + y_offset))
        y_offset += 25
        
        # Progress bars
        self.health_bar.x = self.x + 10
        self.health_bar.y = self.y + y_offset
        self.health_bar.draw(screen)
        y_offset += 22
        
        self.hunger_bar.x = self.x + 10
        self.hunger_bar.y = self.y + y_offset
        self.hunger_bar.draw(screen)
        y_offset += 22
        
        self.thirst_bar.x = self.x + 10
        self.thirst_bar.y = self.y + y_offset
        self.thirst_bar.draw(screen)
        y_offset += 22
        
        self.energy_bar.x = self.x + 10
        self.energy_bar.y = self.y + y_offset
        self.energy_bar.draw(screen)
        y_offset += 25
        
        # Carrying info
        if self.ant_data.get('is_carrying', False):
            carry_text = f"Несёт: {self.ant_data.get('carrying', '')}"
            carry_surf = font_label.render(carry_text, True, (255, 200, 100))
            screen.blit(carry_surf, (self.x + 10, self.y + y_offset))


class HelpScreen:
    """Help screen with controls and tips."""
    
    def __init__(self, screen_width: int, screen_height: int):
        """
        Initialize help screen.
        
        Args:
            screen_width: Screen width
            screen_height: Screen height
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.visible = False
        
        # Panel dimensions
        self.panel_width = 500
        self.panel_height = 550
        self.x = (screen_width - self.panel_width) // 2
        self.y = (screen_height - self.panel_height) // 2
        
        # Colors
        self.bg_color = (30, 30, 40, 240)
        self.border_color = (100, 100, 120)
        self.title_color = (255, 220, 100)
        
        # Controls list
        self.controls = [
            ("Перемещение камеры", "WASD или стрелки", "Движение по карте"),
            ("Масштабирование", "Колёсико мыши", "Приближение/отдаление"),
            ("Выбор муравья", "ЛКМ", "Выбрать муравья для просмотра"),
            ("Контекстное меню", "ПКМ", "Показать действия"),
            ("Уровни", "1 / 2", "Поверхность / Подземелье"),
            ("Сброс камеры", "R", "Вернуться к колонии"),
            ("Отладка", "D", "Показать отладочную инф."),
            ("Феромоны", "P", "Показать феромоны"),
            ("Сетка", "G", "Показать сетку"),
            ("Настройки", "Tab", "Открыть настройки"),
            ("Пауза", "Esc", "Приостановить игру"),
            ("Скорость", "+ / -", "Изменить скорость"),
            ("Помощь", "H", "Показать/скрыть справку"),
        ]
        
    def toggle(self) -> None:
        """Toggle visibility."""
        self.visible = not self.visible
        
    def show(self) -> None:
        """Show the help screen."""
        self.visible = True
        
    def hide(self) -> None:
        """Hide the help screen."""
        self.visible = False
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the help screen."""
        if not self.visible:
            return
        
        # Semi-transparent overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        # Background panel
        surf = pygame.Surface((self.panel_width, self.panel_height), pygame.SRCALPHA)
        surf.fill(self.bg_color)
        pygame.draw.rect(surf, self.border_color, (0, 0, self.panel_width, self.panel_height), 2)
        screen.blit(surf, (self.x, self.y))
        
        # Title
        font_title = pygame.font.Font(None, 32)
        title_surf = font_title.render("Управление и подсказки", True, self.title_color)
        title_rect = title_surf.get_rect(center=(self.x + self.panel_width // 2, self.y + 25))
        screen.blit(title_surf, title_rect)
        
        # Divider
        pygame.draw.line(screen, self.border_color,
                        (self.x + 20, self.y + 55),
                        (self.x + self.panel_width - 20, self.y + 55), 1)
        
        # Controls
        font_key = pygame.font.Font(None, 20)
        font_action = pygame.font.Font(None, 18)
        font_desc = pygame.font.Font(None, 16)
        
        y_offset = 70
        for action, key, desc in self.controls:
            # Key (highlighted)
            key_surf = font_key.render(key, True, (255, 220, 100))
            screen.blit(key_surf, (self.x + 20, self.y + y_offset))
            
            # Action
            action_surf = font_action.render(action, True, (220, 220, 220))
            screen.blit(action_surf, (self.x + 120, self.y + y_offset))
            
            # Description
            desc_surf = font_desc.render(desc, True, (150, 150, 150))
            screen.blit(desc_surf, (self.x + 280, self.y + y_offset))
            
            y_offset += 28
        
        # Footer
        footer_y = self.y + self.panel_height - 30
        footer_surf = font_desc.render("Нажмите H или Esc для закрытия", True, (180, 180, 180))
        footer_rect = footer_surf.get_rect(center=(self.x + self.panel_width // 2, footer_y))
        screen.blit(footer_surf, footer_rect)


class WelcomeScreen:
    """Welcome screen with game description and start button."""
    
    def __init__(self, screen_width: int, screen_height: int,
                 on_start_callback: Callable, on_help_callback: Callable):
        """
        Initialize welcome screen.
        
        Args:
            screen_width: Screen width
            screen_height: Screen height
            on_start_callback: Callback for start button
            on_help_callback: Callback for help button
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # Callbacks
        self.on_start = on_start_callback
        self.on_help = on_help_callback
        
        self.visible = True
        
        # Panel dimensions
        self.panel_width = 600
        self.panel_height = 500
        self.x = (screen_width - self.panel_width) // 2
        self.y = (screen_height - self.panel_height) // 2
        
        # Colors
        self.bg_color = (30, 30, 40, 245)
        self.border_color = (100, 100, 120)
        self.title_color = (255, 220, 100)
        
        # Buttons
        button_width = 180
        button_height = 45
        button_spacing = 20
        
        self.start_button = Button(
            x=self.x + self.panel_width // 2 - button_width // 2,
            y=self.y + 340,
            width=button_width,
            height=button_height,
            text="Начать игру",
            callback=on_start_callback,
            color=(60, 100, 60),
            hover_color=(80, 130, 80)
        )
        
        self.help_button = Button(
            x=self.x + self.panel_width // 2 - button_width // 2,
            y=self.y + 340 + button_height + button_spacing,
            width=button_width,
            height=button_height,
            text="Помощь",
            callback=on_help_callback,
            color=(60, 60, 80),
            hover_color=(80, 80, 100)
        )
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the welcome screen."""
        if not self.visible:
            return
        
        # Background gradient
        for y in range(self.screen_height):
            color_val = int(20 + (y / self.screen_height) * 30)
            pygame.draw.line(screen, (color_val, color_val // 2, 0),
                           (0, y), (self.screen_width, y))
        
        # Panel background
        surf = pygame.Surface((self.panel_width, self.panel_height), pygame.SRCALPHA)
        surf.fill(self.bg_color)
        pygame.draw.rect(surf, self.border_color, 
                        (0, 0, self.panel_width, self.panel_height), 2)
        screen.blit(surf, (self.x, self.y))
        
        # Title
        font_title = pygame.font.Font(None, 48)
        title_surf = font_title.render("Симулятор Муравейника", True, self.title_color)
        title_rect = title_surf.get_rect(center=(self.x + self.panel_width // 2, self.y + 40))
        # Shadow
        shadow_surf = font_title.render("Симулятор Муравейника", True, (50, 30, 0))
        screen.blit(shadow_surf, (title_rect.x + 2, title_rect.y + 2))
        screen.blit(title_surf, title_rect)
        
        # Description
        font_desc = pygame.font.Font(None, 20)
        font_desc_small = pygame.font.Font(None, 18)
        
        description_lines = [
            "Добро пожаловать в мир муравьёв!",
            "",
            "Ваша задача - построить процветающую колонию.",
            "Управляйте рабочими муравьями, добывайте еду и воду,",
            "защищайте колонию от врагов и расширяйте подземелье.",
            "",
            "Основные цели:",
            "• Собирайте еду и воду для колонии",
            "• Строить новые комнаты для муравьёв",
            "• Защищайте матку и потомство",
            "• Изучайте подземный мир",
        ]
        
        y_offset = 100
        for line in description_lines:
            if line.startswith("•"):
                color = (255, 200, 100)
            elif line == "":
                y_offset += 10
                continue
            else:
                color = (200, 200, 200)
            
            text_surf = font_desc.render(line, True, color)
            screen.blit(text_surf, (self.x + 30, self.y + y_offset))
            y_offset += 22
        
        # Draw buttons
        self.start_button.draw(screen)
        self.help_button.draw(screen)
        
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click on buttons."""
        if self.start_button.handle_click(mx, my):
            self.visible = False
            return True
        if self.help_button.handle_click(mx, my):
            return True
        return False
        
    def update_hover(self, mx: int, my: int) -> None:
        """Update hover states."""
        self.start_button.update_hover(mx, my)
        self.help_button.update_hover(mx, my)


class BuildingToolbar:
    """Extended toolbar with building options and costs."""
    
    def __init__(self, x: int, y: int, width: int):
        """
        Initialize building toolbar.
        
        Args:
            x, y: Screen position
            width: Toolbar width
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = 80
        
        # Building options with costs
        self.buildings = [
            {"id": "warehouse", "name": "Склад", "icon": "🏠", 
             "cost_food": 50, "cost_water": 30, "width": 4, "height": 3},
            {"id": "nursery", "name": "Ясли", "icon": "👶", 
             "cost_food": 30, "cost_water": 20, "width": 3, "height": 3},
            {"id": "queen_chamber", "name": "Тронный зал", "icon": "👑", 
             "cost_food": 100, "cost_water": 50, "width": 5, "height": 4},
            {"id": "barracks", "name": "Казарма", "icon": "⚔️", 
             "cost_food": 40, "cost_water": 20, "width": 4, "height": 3},
            {"id": "tunnel", "name": "Туннель", "icon": "🕳️", 
             "cost_food": 20, "cost_water": 10, "width": 2, "height": 2},
        ]
        
        self.buttons: List[Button] = []
        self.selected_index: int = -1
        
        # Colors
        self.bg_color = (40, 40, 50, 230)
        self.border_color = (80, 80, 100)
        
        # Create buttons
        self._create_buttons()
        
    def _create_buttons(self) -> None:
        """Create building buttons."""
        button_size = 50
        spacing = 5
        buttons_per_row = min(len(self.buildings), 5)
        row = 0
        col = 0
        
        for i, building in enumerate(self.buildings):
            btn_x = self.x + 10 + col * (button_size + spacing)
            btn_y = self.y + 10 + row * (button_size + spacing)
            
            button = Button(
                x=btn_x, y=btn_y,
                width=button_size, height=button_size,
                text=building["icon"],
                color=(60, 60, 80),
                hover_color=(80, 80, 100)
            )
            self.buttons.append(button)
            
            col += 1
            if col >= buttons_per_row:
                col = 0
                row += 1
                
    def set_selected(self, index: int) -> None:
        """Set selected building."""
        self.selected_index = index
        
    def get_selected(self) -> Optional[Dict]:
        """Get selected building info."""
        if 0 <= self.selected_index < len(self.buildings):
            return self.buildings[self.selected_index]
        return None
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the building toolbar."""
        # Background
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        surf.fill(self.bg_color)
        pygame.draw.rect(surf, self.border_color, (0, 0, self.width, self.height), 2)
        screen.blit(surf, (self.x, self.y))
        
        # Draw title
        font = pygame.font.Font(None, 18)
        title_surf = font.render("Строительство:", True, (180, 180, 180))
        screen.blit(title_surf, (self.x + 10, self.y + 5))
        
        # Draw buttons
        for i, button in enumerate(self.buttons):
            # Highlight selected
            if i == self.selected_index:
                pygame.draw.rect(screen, (255, 200, 100),
                               (button.x - 2, button.y - 2,
                                button.width + 4, button.height + 4), 2)
            button.draw(screen)
            
            # Draw cost below button
            building = self.buildings[i]
            cost_text = f"{building['cost_food']}🍖"
            cost_surf = font.render(cost_text, True, (255, 165, 0))
            screen.blit(cost_surf, (button.x + 2, button.y + button.height + 2))
        
    def handle_click(self, mx: int, my: int) -> Optional[Dict]:
        """Handle click. Returns selected building or None."""
        for i, button in enumerate(self.buttons):
            if button.handle_click(mx, my):
                self.selected_index = i
                return self.buildings[i]
        return None
        
    def update_hover(self, mx: int, my: int) -> None:
        """Update hover states."""
        for button in self.buttons:
            button.update_hover(mx, my)


class UIManager:
    """Manages all UI elements."""
    
    def __init__(self, screen_width: int, screen_height: int):
        """Initialize UI manager."""
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # UI Components
        self.stats_panel = Panel(x=10, y=10, width=200, height=250, title="Колония")
        self.minimap = MiniMap(x=screen_width - 170, y=screen_height - 130,
                               width=160, height=120,
                               world_width=200, world_height=200)
        self.toolbar = ToolBar(x=10, y=screen_height - 60, width=300)
        self.level_selector = LevelSelector(x=screen_width - 50, y=10, num_levels=5)
        self.context_menu = ContextMenu()
        self.settings_panel = SettingsPanel(x=screen_width // 2 - 150,
                                            y=screen_height // 2 - 150,
                                            width=300, height=250)
        self.selection_info = SelectionInfo(x=10, y=270, width=200)
        
        # New UI components
        self.ant_info_panel = AntInfoPanel(x=10, y=270, width=250)
        self.help_screen = HelpScreen(screen_width, screen_height)
        self.welcome_screen = WelcomeScreen(
            screen_width, screen_height,
            on_start_callback=lambda: None,
            on_help_callback=lambda: self.help_screen.toggle()
        )
        self.building_toolbar = BuildingToolbar(x=screen_width // 2 - 180, 
                                                 y=screen_height - 100, width=360)
        
        # Settings panel hidden by default
        self.settings_panel.visible = False
        
        # Show welcome screen initially
        self.show_welcome = True
        
        # Initialize stats display
        self._init_stats_panel()
        
    def _init_stats_panel(self) -> None:
        """Initialize statistics panel elements."""
        y = 35
        stats = [
            ("population", "Население", (200, 200, 200)),
            ("workers", "Рабочие", (139, 90, 43)),
            ("soldiers", "Солдаты", (178, 34, 34)),
            ("nurses", "Няни", (255, 182, 193)),
            ("queen", "Матка", (255, 215, 0)),
            ("food", "Еда", (255, 165, 0)),
            ("water", "Вода", (30, 144, 255)),
            ("eggs", "Яйца", (240, 240, 240)),
            ("larvae", "Личинки", (200, 180, 150)),
            ("enemies", "Враги", (255, 50, 50)),
        ]
        
        self.stat_displays: Dict[str, StatDisplay] = {}
        for key, label, color in stats:
            self.stat_displays[key] = StatDisplay(
                x=self.stats_panel.x + 5, y=self.stats_panel.y + y,
                width=190, height=20,
                label=label, value=0, icon_color=color
            )
            y += 22
            
    def update_stats(self, stats: Dict[str, Any]) -> None:
        """Update statistics display."""
        for key, display in self.stat_displays.items():
            if key in stats:
                display.value = stats[key]
                
    def update_minimap(self, colony, enemies, world) -> None:
        """Update minimap with entity positions."""
        self.minimap.clear_all()
        
        # Add colony entrance
        if colony:
            self.minimap.add_poi(
                colony.entrance_position[0],
                colony.entrance_position[1],
                (255, 215, 0)  # Gold
            )
            
            # Add rooms
            for room in colony.room_manager.rooms:
                self.minimap.add_room(room.center[0], room.center[1])
                
            # Add ants
            for ant in colony.ant_manager.ants:
                if ant.is_alive:
                    ant_type = ant.ant_type.name.lower()
                    self.minimap.add_ant(int(ant.x), int(ant.y), ant_type)
        
        # Add enemies
        if enemies:
            for enemy in enemies.enemies:
                self.minimap.add_enemy(int(enemy.x), int(enemy.y))
                
    def draw(self, screen: pygame.Surface) -> None:
        """Draw all UI elements."""
        # Draw welcome screen if visible
        if self.show_welcome:
            self.welcome_screen.draw(screen)
            return
        
        # Draw panels
        self.stats_panel.draw(screen)
        
        # Draw stat displays
        for display in self.stat_displays.values():
            display.draw(screen)
            
        # Draw minimap
        self.minimap.draw(screen)
        
        # Draw toolbar
        self.toolbar.draw(screen)
        
        # Draw level selector
        self.level_selector.draw(screen)
        
        # Draw context menu
        self.context_menu.draw(screen)
        
        # Draw settings panel if visible
        if self.settings_panel.visible:
            self.settings_panel.draw(screen)
            
        # Draw selection info (legacy)
        # self.selection_info.draw(screen)
        
        # Draw ant info panel
        self.ant_info_panel.draw(screen)
        
        # Draw help screen if visible
        self.help_screen.draw(screen)
        
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click. Returns True if UI consumed the click."""
        # Welcome screen clicks
        if self.show_welcome:
            return self.welcome_screen.handle_click(mx, my)
        
        # Help screen clicks
        if self.help_screen.visible:
            return True  # Just close on any click
            
        # Context menu first
        if self.context_menu.visible:
            return self.context_menu.handle_click(mx, my)
            
        # Settings panel
        if self.settings_panel.visible:
            if self.settings_panel.contains(mx, my):
                return self.settings_panel.handle_click(mx, my)
            else:
                self.settings_panel.visible = False
                return True
                
        # Other UI elements
        if self.toolbar.handle_click(mx, my):
            return True
        if self.level_selector.handle_click(mx, my):
            return True
            
        return False
        
    def handle_right_click(self, mx: int, my: int) -> bool:
        """Handle right mouse click."""
        # Show context menu
        return False
        
    def update_hover(self, mx: int, my: int) -> None:
        """Update hover states."""
        if self.show_welcome:
            self.welcome_screen.update_hover(mx, my)
            return
            
        self.toolbar.update_hover(mx, my)
        self.context_menu.update_hover(mx, my)
        
    def show_context_menu(self, x: int, y: int, 
                         items: List[Tuple[str, Callable]]) -> None:
        """Show context menu with items."""
        self.context_menu.show(x, y, items)
        
    def toggle_settings(self) -> None:
        """Toggle settings panel visibility."""
        self.settings_panel.visible = not self.settings_panel.visible
        
    def toggle_help(self) -> None:
        """Toggle help screen."""
        self.help_screen.toggle()
        
    def hide_welcome(self) -> None:
        """Hide welcome screen and start game."""
        self.show_welcome = False
