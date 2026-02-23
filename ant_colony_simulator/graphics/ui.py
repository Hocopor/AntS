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
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the progress bar."""
        if not self.visible:
            return
            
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
            font = pygame.font.Font(None, 16)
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
        
        # Points of interest
        self.poi: List[Tuple[int, int, Tuple[int, int, int]]] = []
        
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
        
    def add_poi(self, world_x: int, world_y: int, 
                color: Tuple[int, int, int]) -> None:
        """Add a point of interest."""
        self.poi.append((world_x, world_y, color))
        
    def clear_poi(self) -> None:
        """Clear all points of interest."""
        self.poi.clear()
        
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the mini-map."""
        # Background
        pygame.draw.rect(screen, self.bg_color,
                        (self.x, self.y, self.width, self.height))
        
        # Draw POIs
        for wx, wy, color in self.poi:
            mx, my = self.world_to_minimap(wx, wy)
            if (self.x <= mx <= self.x + self.width and
                self.y <= my <= self.y + self.height):
                pygame.draw.circle(screen, color, (mx, my), 2)
        
        # Draw viewport rectangle
        if self.viewport_rect.width > 0:
            pygame.draw.rect(screen, (255, 255, 255), self.viewport_rect, 1)
        
        # Border
        pygame.draw.rect(screen, self.border_color,
                        (self.x, self.y, self.width, self.height), 2)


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


class UIManager:
    """Manages all UI elements."""
    
    def __init__(self, screen_width: int, screen_height: int):
        """Initialize UI manager."""
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # UI Components
        self.stats_panel = Panel(x=10, y=10, width=200, height=250, title="Колония")
        self.minimap = MiniMap(x=screen_width - 160, y=screen_height - 120,
                               width=150, height=110,
                               world_width=200, world_height=200)
        self.toolbar = ToolBar(x=10, y=screen_height - 60, width=300)
        self.level_selector = LevelSelector(x=screen_width - 50, y=10, num_levels=5)
        self.context_menu = ContextMenu()
        self.settings_panel = SettingsPanel(x=screen_width // 2 - 150,
                                            y=screen_height // 2 - 150,
                                            width=300, height=250)
        self.selection_info = SelectionInfo(x=10, y=270, width=200)
        
        # Settings panel hidden by default
        self.settings_panel.visible = False
        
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
            ("food", "Еда", (255, 165, 0)),
            ("water", "Вода", (30, 144, 255)),
            ("queen_health", "Здоровье матки", (255, 215, 0)),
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
                
    def draw(self, screen: pygame.Surface) -> None:
        """Draw all UI elements."""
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
            
        # Draw selection info
        self.selection_info.draw(screen)
        
    def handle_click(self, mx: int, my: int) -> bool:
        """Handle mouse click. Returns True if UI consumed the click."""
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
        self.toolbar.update_hover(mx, my)
        self.context_menu.update_hover(mx, my)
        
    def show_context_menu(self, x: int, y: int, 
                         items: List[Tuple[str, Callable]]) -> None:
        """Show context menu with items."""
        self.context_menu.show(x, y, items)
        
    def toggle_settings(self) -> None:
        """Toggle settings panel visibility."""
        self.settings_panel.visible = not self.settings_panel.visible
