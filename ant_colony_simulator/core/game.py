"""
Game Core Module - Main game loop and state management
"""

import pygame
import sys
from enum import Enum, auto
from typing import Optional, Dict, Any, List, Tuple

from core.input_handler import InputHandler
from core.config import get_config
from core.profiler import get_profiler
from world.world import World
from world.camera import Camera
from colony import Colony
from entities.enemy import EnemyManager
from entities.day_night import DayNightCycle
from entities.season import SeasonManager, Season
from entities.enemy_colony import EnemyColonyManager
from graphics.renderer import GameRenderer
from graphics.ui import UIManager, ContextMenu, SelectionInfo, AntInfoPanel, HelpScreen, WelcomeScreen


class GameState(Enum):
    """Game state enumeration"""
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    SAVING = auto()
    LOADING = auto()


class Game:
    """
    Main game class that manages the game loop, systems, and state.
    
    Attributes:
        screen: Pygame display surface
        clock: Pygame clock for FPS control
        state: Current game state
        input_handler: Handles user input
        world: Game world instance
        camera: Camera for viewport management
        colony: Colony management instance
        enemy_manager: Enemy management instance
        day_night: Day/night cycle instance
        running: Whether the game is running
        fps: Target FPS
    """
    
    def __init__(self, width: int = 1280, height: int = 720, fps: int = 60):
        """
        Initialize the game.
        
        Args:
            width: Screen width in pixels
            height: Screen height in pixels
            fps: Target frames per second
        """
        pygame.init()
        pygame.display.set_caption("Ant Colony Simulator")
        
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        self.fps = fps
        self.width = width
        self.height = height
        
        self.state = GameState.MENU
        self.running = True
        
        # Initialize systems
        self.input_handler = InputHandler()
        self.camera = Camera(width, height)
        self.world: Optional[World] = None
        self.colony: Optional[Colony] = None
        self.enemy_manager: Optional[EnemyManager] = None
        self.day_night: Optional[DayNightCycle] = None
        self.season_manager: Optional[SeasonManager] = None
        self.enemy_colony_manager: Optional[EnemyColonyManager] = None
        
        # Graphics systems
        self.renderer = GameRenderer(width, height)
        self.ui_manager = UIManager(width, height)
        
        # Fonts
        self.font_large = pygame.font.Font(None, 74)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        
        # Debug mode
        self.debug_mode = False
        self.show_pheromones = True
        self.show_grid = False
        
        # Selection system
        self.selected_entity = None
        self.selected_type = None
        
        # Building mode
        self.building_mode = False
        self.selected_room_type = None
        
        # Simulation speed
        self.simulation_speed = 1.0
        
        # Setup UI callbacks
        self._setup_ui_callbacks()
        
    def _setup_ui_callbacks(self) -> None:
        """Setup UI element callbacks."""
        # Level selector callback
        self.ui_manager.level_selector.on_level_change = self._on_level_change
        
        # Toolbar buttons
        self.ui_manager.toolbar.add_button("🏠", self._select_warehouse)
        self.ui_manager.toolbar.add_button("👶", self._select_nursery)
        self.ui_manager.toolbar.add_button("👑", self._select_queen_chamber)
        self.ui_manager.toolbar.add_button("⚔️", self._select_barracks)
        self.ui_manager.toolbar.add_button("❌", self._cancel_building)
        
        # Welcome screen start button callback
        self.ui_manager.welcome_screen.on_start = self.new_game
        
    def _on_level_change(self, level: int) -> None:
        """Handle level change from UI."""
        if self.world:
            self.world.current_level = level
            
    def _select_warehouse(self) -> None:
        """Select warehouse for building."""
        self.building_mode = True
        self.selected_room_type = "warehouse"
        
    def _select_nursery(self) -> None:
        """Select nursery for building."""
        self.building_mode = True
        self.selected_room_type = "nursery"
        
    def _select_queen_chamber(self) -> None:
        """Select queen chamber for building."""
        self.building_mode = True
        self.selected_room_type = "queen_chamber"
        
    def _select_barracks(self) -> None:
        """Select barracks for building."""
        self.building_mode = True
        self.selected_room_type = "barracks"
        
    def _cancel_building(self) -> None:
        """Cancel building mode."""
        self.building_mode = False
        self.selected_room_type = None
        self.ui_manager.toolbar.set_selected(-1)
        
    def new_game(self) -> None:
        """Start a new game with fresh world."""
        # Hide welcome screen
        self.ui_manager.hide_welcome()
        
        config = get_config()
        
        # Create world
        self.world = World(seed=42)
        
        # Create colony at a good starting position (not 0,0)
        # The entrance will be created at this position
        start_x, start_y = 25, 139
        self.colony = Colony()
        self.colony.initialize(
            entrance_x=start_x, entrance_y=start_y,
            num_workers=5, num_soldiers=2, num_nurses=2
        )
        
        # Create enemy manager
        self.enemy_manager = EnemyManager()
        
        # Create day/night cycle
        self.day_night = DayNightCycle()
        
        # Create season manager
        self.season_manager = SeasonManager()
        self.season_manager.days_per_season = config.season.days_per_season
        
        # Create enemy colony manager
        self.enemy_colony_manager = EnemyColonyManager()
        self.enemy_colony_manager.max_colonies = config.enemy_colony.max_enemy_colonies
        self.enemy_colony_manager.min_distance_from_player = config.enemy_colony.min_distance_from_player
        self.enemy_colony_manager.max_distance_from_player = config.enemy_colony.max_distance_from_player
        
        # Set camera position to colony entrance
        self.camera.set_position(start_x, start_y)
        
        # Update minimap
        self._update_minimap()
        
        self.state = GameState.PLAYING
        
    def _update_minimap(self) -> None:
        """Update minimap with colony info."""
        if not self.colony:
            return
            
        self.ui_manager.minimap.clear_poi()
        
        # Add colony entrance
        self.ui_manager.minimap.add_poi(
            self.colony.entrance_position[0],
            self.colony.entrance_position[1],
            (255, 215, 0)  # Gold
        )
        
        # Add rooms
        for room in self.colony.room_manager.rooms:
            color = (100, 200, 100)  # Green for rooms
            self.ui_manager.minimap.add_poi(room.center[0], room.center[1], color)
            
    def handle_events(self) -> None:
        """Process all pygame events."""
        for event in pygame.event.get():
            # Pass all events to input handler for keyboard/mouse tracking
            self.input_handler.handle_event(event)
            
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_mouse_button(event)
            elif event.type == pygame.MOUSEWHEEL:
                self._handle_mouse_wheel(event)
            elif event.type == pygame.MOUSEMOTION:
                self._handle_mouse_motion(event)
                
    def _handle_keydown(self, event) -> None:
        """Handle key press events."""
        if event.key == pygame.K_ESCAPE:
            if self.state == GameState.PLAYING:
                if self.building_mode:
                    self._cancel_building()
                elif self.ui_manager.settings_panel.visible:
                    self.ui_manager.settings_panel.visible = False
                else:
                    self.state = GameState.PAUSED
            elif self.state == GameState.PAUSED:
                self.state = GameState.PLAYING
        elif event.key == pygame.K_n and self.state == GameState.MENU:
            self.new_game()
        elif event.key == pygame.K_d and self.state == GameState.PLAYING:
            self.debug_mode = not self.debug_mode
        elif event.key == pygame.K_p and self.state == GameState.PLAYING:
            self.show_pheromones = not self.show_pheromones
            self.renderer.show_pheromones = self.show_pheromones
        elif event.key == pygame.K_g and self.state == GameState.PLAYING:
            self.show_grid = not self.show_grid
            self.renderer.show_grid = self.show_grid
        elif event.key == pygame.K_1 and self.state == GameState.PLAYING:
            # Switch to surface level
            if self.world:
                self.world.current_level = 0
                self.ui_manager.level_selector.set_level(0)
        elif event.key == pygame.K_2 and self.state == GameState.PLAYING:
            # Switch to underground level
            if self.world:
                self.world.current_level = 1
                self.ui_manager.level_selector.set_level(1)
        elif event.key == pygame.K_r and self.state == GameState.PLAYING:
            # Reset to colony entrance
            if self.colony:
                self.camera.set_position(
                    self.colony.entrance_position[0],
                    self.colony.entrance_position[1]
                )
        elif event.key == pygame.K_TAB and self.state == GameState.PLAYING:
            # Toggle settings panel (changed from S to TAB to avoid conflict with movement)
            self.ui_manager.toggle_settings()
        elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
            # Increase simulation speed
            self.simulation_speed = min(4.0, self.simulation_speed + 0.5)
        elif event.key == pygame.K_MINUS:
            # Decrease simulation speed
            self.simulation_speed = max(0.25, self.simulation_speed - 0.5)
        elif event.key == pygame.K_h:
            # Toggle help screen
            self.ui_manager.toggle_help()
                
    def _handle_mouse_button(self, event) -> None:
        """Handle mouse button events."""
        mx, my = event.pos
        
        if event.button == 1:  # Left click
            # Check UI first
            if self.ui_manager.handle_click(mx, my):
                return
                
            # Handle game world click
            if self.state == GameState.PLAYING:
                if self.building_mode and self.selected_room_type:
                    self._handle_building_click(mx, my)
                else:
                    self._handle_selection_click(mx, my)
                    
        elif event.button == 3:  # Right click
            # Cancel building or show context menu
            if self.building_mode:
                self._cancel_building()
            elif self.state == GameState.PLAYING:
                self._show_context_menu(mx, my)
                
    def _handle_mouse_wheel(self, event) -> None:
        """Handle mouse wheel events."""
        if event.y > 0:
            self.camera.zoom_in()
        elif event.y < 0:
            self.camera.zoom_out()
            
    def _handle_mouse_motion(self, event) -> None:
        """Handle mouse motion events."""
        self.ui_manager.update_hover(*event.pos)
        
    def _handle_building_click(self, mx: int, my: int) -> None:
        """Handle click in building mode."""
        if not self.world or not self.colony:
            return
            
        world_pos = self.camera.screen_to_world((mx, my))
        
        # Try to place room
        success = self.colony.building_system.start_room_project(
            world_pos[0], world_pos[1],
            self.selected_room_type,
            self.world, self.colony.room_manager
        )
        
        if success:
            # Visual feedback
            self.renderer.emit_dig_particles(
                world_pos[0] * self.camera.scaled_tile_size,
                world_pos[1] * self.camera.scaled_tile_size
            )
            
    def _handle_selection_click(self, mx: int, my: int) -> None:
        """Handle click for entity selection."""
        if not self.colony or not self.world:
            return
            
        world_pos = self.camera.screen_to_world((mx, my))
        
        # Check for ant at position
        selected_ant = None
        for ant in self.colony.ant_manager.ants:
            if not ant.is_alive:
                continue
            if ant.level != self.world.current_level:
                continue
            if int(ant.x) == world_pos[0] and int(ant.y) == world_pos[1]:
                selected_ant = ant
                break
                
        if selected_ant:
            self._select_ant(selected_ant)
        else:
            # Check for tile info
            tile = self.world.get_tile(world_pos[0], world_pos[1], self.world.current_level)
            if tile:
                self._select_tile(tile, world_pos)
            else:
                self._clear_selection()
                
    def _select_ant(self, ant) -> None:
        """Select an ant and show its info."""
        self.selected_entity = ant
        self.selected_type = 'ant'
        
        # Mark ant as selected
        ant.selected = True
        
        # Show info in the new AntInfoPanel
        self.ui_manager.ant_info_panel.set_ant(ant)
        
        # Also show in legacy selection info for compatibility
        ant_type_name = ant.ant_type.name.capitalize()
        state_name = ant.state.name.capitalize()
        
        info_data = {
            'Состояние': state_name,
            'Здоровье': f"{ant.health}/{ant.max_health}",
            'Голод': f"{ant.hunger:.0f}%",
            'Жажда': f"{ant.thirst:.0f}%",
            'Энергия': f"{ant.energy:.0f}",
            'Уровень': ant.level,
        }
        
        if ant.is_carrying:
            info_data['Несёт'] = f"{ant.carrying} ({ant.carrying_amount})"
            
        self.ui_manager.selection_info.show_entity(f"Муравей ({ant_type_name})", info_data)
        
    def _select_tile(self, tile, world_pos: Tuple[int, int]) -> None:
        """Select a tile and show its info."""
        self.selected_entity = tile
        self.selected_type = 'tile'
        
        tile_type_name = tile.type.name.capitalize()
        
        info_data = {
            'Тип': tile_type_name,
            'Позиция': f"({world_pos[0]}, {world_pos[1]})",
            'Уровень': tile.level,
        }
        
        if tile.is_diggable:
            info_data['Прочность'] = tile.hardness
        if tile.has_resource:
            info_data['Ресурс'] = f"{tile.resource_amount}"
            
        self.ui_manager.selection_info.show_entity("Тайл", info_data)
        
    def _clear_selection(self) -> None:
        """Clear current selection."""
        if self.selected_entity and self.selected_type == 'ant':
            self.selected_entity.selected = False
        self.selected_entity = None
        self.selected_type = None
        self.ui_manager.selection_info.hide()
        
    def _show_context_menu(self, mx: int, my: int) -> None:
        """Show context menu at position."""
        if not self.colony or not self.world:
            return
            
        world_pos = self.camera.screen_to_world((mx, my))
        tile = self.world.get_tile(world_pos[0], world_pos[1], self.world.current_level)
        
        menu_items = []
        
        # Add context-sensitive options
        if tile:
            if tile.type.name == 'FOOD':
                menu_items.append(("Собрать еду", lambda: self._mark_resource(world_pos, 'food')))
            elif tile.type.name == 'WATER':
                menu_items.append(("Собрать воду", lambda: self._mark_resource(world_pos, 'water')))
            elif tile.is_diggable:
                menu_items.append(("Вырыть здесь", lambda: self._mark_dig(world_pos)))
                
        # Always add building options
        menu_items.append(("Построить склад", lambda: self._start_building('warehouse')))
        menu_items.append(("Построить ясли", lambda: self._start_building('nursery')))
        
        if menu_items:
            self.ui_manager.show_context_menu(mx, my, menu_items)
            
    def _mark_resource(self, pos: Tuple[int, int], resource_type: str) -> None:
        """Mark a resource for collection."""
        # This would signal workers to collect from this location
        if self.colony and self.world:
            # Deposit pheromone to attract workers
            from pheromones.pheromone import PheromoneType
            self.colony.pheromone_manager.add_pheromone(
                pos[0], pos[1],
                PheromoneType.FOOD, 0.8, self.world.current_level
            )
            
    def _mark_dig(self, pos: Tuple[int, int]) -> None:
        """Mark a tile for digging."""
        if not self.colony or not self.world:
            return
            
        # Add dig task through building system
        level = self.world.current_level
        success = self.colony.building_system.add_dig_task(pos[0], pos[1], level)
        
        if success:
            # Deposit pheromone to attract workers
            from pheromones.pheromone import PheromoneType
            self.colony.pheromone_manager.add_pheromone(
                pos[0], pos[1],
                PheromoneType.HOME_PATH, 0.7, level
            )
            
            # Visual feedback
            self.renderer.emit_dig_particles(
                pos[0] * self.camera.scaled_tile_size,
                pos[1] * self.camera.scaled_tile_size
            )
        
    def _start_building(self, room_type: str) -> None:
        """Start building mode with selected room type."""
        self.building_mode = True
        self.selected_room_type = room_type
        
        # Update toolbar selection
        type_to_index = {
            'warehouse': 0,
            'nursery': 1,
            'queen_chamber': 2,
            'barracks': 3,
        }
        self.ui_manager.toolbar.set_selected(type_to_index.get(room_type, -1))
        
    def update(self, dt: float) -> None:
        """
        Update all game systems.
        
        Args:
            dt: Delta time in seconds since last frame
        """
        if self.state != GameState.PLAYING:
            return
        
        profiler = get_profiler()
        profiler.begin_frame()
        
        # Apply simulation speed
        dt *= self.simulation_speed
        
        # Handle camera movement via keyboard and mouse
        profiler.start("camera_update")
        
        # Get keyboard movement from input handler
        dx, dy = self.input_handler.get_camera_movement(self.width, self.height, dt)
        self.camera.set_keyboard_movement(dx, dy)
        
        # Update camera with mouse position for edge scrolling
        mouse_pos = pygame.mouse.get_pos()
        self.camera.update(mouse_pos, dt)
        
        # Clear frame state for input handler
        self.input_handler.clear_frame_state()
        
        profiler.end("camera_update")
        
        # Update day/night cycle
        profiler.start("day_night_update")
        if self.day_night:
            self.day_night.update(dt)
        profiler.end("day_night_update")
        
        # Update season manager
        profiler.start("season_update")
        if self.season_manager and self.day_night:
            self.season_manager.update(dt, self.day_night)
        profiler.end("season_update")
        
        # Update world
        profiler.start("world_update")
        if self.world:
            self.world.update(dt, self.camera)
        profiler.end("world_update")
        
        # Update colony with seasonal effects
        profiler.start("colony_update")
        if self.colony and self.world:
            # Apply seasonal activity modifier
            activity_modifier = 1.0
            if self.season_manager:
                activity_modifier = self.season_manager.ant_activity_modifier
            self.colony.update(dt * activity_modifier, self.world, self.enemy_manager)
        profiler.end("colony_update")
        
        # Update enemies with seasonal effects
        profiler.start("enemy_update")
        if self.enemy_manager and self.colony and self.day_night:
            enemy_dt = dt
            if self.season_manager:
                enemy_dt *= self.season_manager.enemy_activity
            self.enemy_manager.update(
                enemy_dt, self.day_night,
                (float(self.colony.entrance_position[0]), 
                 float(self.colony.entrance_position[1]))
            )
        profiler.end("enemy_update")
        
        # Update enemy colonies
        profiler.start("enemy_colony_update")
        if self.enemy_colony_manager and self.world:
            self.enemy_colony_manager.update(
                dt, self.world, self.colony, self.season_manager
            )
        profiler.end("enemy_colony_update")
        
        # Update renderer
        profiler.start("renderer_update")
        self.renderer.update(dt)
        profiler.end("renderer_update")
        
        # Update UI stats
        if self.colony:
            self._update_ui_stats()
            
        # Update minimap viewport
        self._update_minimap_viewport()
        
    def _update_ui_stats(self) -> None:
        """Update UI statistics display."""
        if not self.colony:
            return
            
        stats = self.colony.statistics
        
        ui_stats = {
            'population': stats.get('population', 0),
            'workers': stats.get('population_by_type', {}).get('WORKER', 0),
            'soldiers': stats.get('population_by_type', {}).get('SOLDIER', 0),
            'nurses': stats.get('population_by_type', {}).get('NURSE', 0),
            'food': stats.get('food_stored', 0),
            'water': stats.get('water_stored', 0),
            'queen_health': 100,  # Would get from queen
            'eggs': stats.get('eggs', 0),
            'larvae': stats.get('larvae', 0),
            'enemies': self.enemy_manager.enemy_count if self.enemy_manager else 0,
        }
        
        self.ui_manager.update_stats(ui_stats)
        
        # Update minimap with colony and enemy data
        self.ui_manager.update_minimap(self.colony, self.enemy_manager, self.world)
        
    def _update_minimap_viewport(self) -> None:
        """Update minimap viewport indicator."""
        if self.world:
            bounds = self.camera.get_visible_bounds()
            self.ui_manager.minimap.set_viewport(
                bounds[0], bounds[1],
                bounds[2] - bounds[0],
                bounds[3] - bounds[1]
            )
            
    def draw(self) -> None:
        """Render the current frame."""
        self.screen.fill((0, 0, 0))  # Clear screen with black
        
        if self.state == GameState.MENU:
            self._draw_menu()
        elif self.state == GameState.PLAYING:
            self._draw_game()
        elif self.state == GameState.PAUSED:
            self._draw_game()
            self._draw_pause_overlay()
            
        pygame.display.flip()
        
    def _draw_menu(self) -> None:
        """Draw the main menu."""
        # Background gradient
        for y in range(self.height):
            color_val = int(20 + (y / self.height) * 30)
            pygame.draw.line(self.screen, (color_val, color_val // 2, 0),
                           (0, y), (self.width, y))
        
        # Title with shadow
        title_shadow = self.font_large.render("Ant Colony Simulator", True, (50, 30, 0))
        title = self.font_large.render("Ant Colony Simulator", True, (255, 200, 100))
        title_rect = title.get_rect(center=(self.width // 2, 150))
        self.screen.blit(title_shadow, (title_rect.x + 3, title_rect.y + 3))
        self.screen.blit(title, title_rect)
        
        # Draw decorative ants
        self._draw_menu_ants()
        
        # Instructions
        start_text = self.font_medium.render("Нажмите 'N' для начала игры", True, (200, 200, 200))
        start_rect = start_text.get_rect(center=(self.width // 2, 350))
        self.screen.blit(start_text, start_rect)
        
        # Controls info
        controls = [
            "Управление:",
            "WASD/Стрелки - Перемещение камеры",
            "Колёсико мыши - Масштаб",
            "Мышь у края экрана - Прокрутка",
            "1/2 - Переключение уровней",
            "D - Отладочная информация",
            "P - Показать феромоны",
            "G - Показать сетку",
            "Tab - Настройки",
            "R - Сброс камеры",
            "ESC - Пауза/Продолжить"
        ]
        
        y_offset = 420
        for line in controls:
            text = self.font_small.render(line, True, (150, 150, 150))
            text_rect = text.get_rect(center=(self.width // 2, y_offset))
            self.screen.blit(text, text_rect)
            y_offset += 22
            
    def _draw_menu_ants(self) -> None:
        """Draw decorative ants on menu."""
        import math
        import time
        
        t = time.time()
        
        # Draw several ants moving in a pattern
        for i in range(5):
            x = int(self.width // 2 + math.sin(t + i * 1.5) * 200)
            y = int(250 + math.cos(t * 0.5 + i) * 20)
            
            # Draw simple ant shape
            color = (139, 69, 19)
            pygame.draw.circle(self.screen, color, (x, y), 6)  # Body
            pygame.draw.circle(self.screen, color, (x + 8, y), 4)  # Head
            pygame.draw.ellipse(self.screen, color, (x - 12, y - 3, 10, 6))  # Abdomen
            
    def _draw_game(self) -> None:
        """Draw the game world."""
        # Use the new renderer
        self.renderer.render_frame(
            self.screen,
            self.world,
            self.colony,
            self.camera,
            self.day_night,
            self.enemy_manager,
            self.season_manager,
            self.enemy_colony_manager
        )
            
        # Draw UI
        self._draw_ui()
        
        # Draw debug info
        if self.debug_mode:
            self._draw_debug()
            
        # Draw building preview
        if self.building_mode:
            self._draw_building_preview()
            
    def _draw_building_preview(self) -> None:
        """Draw building mode preview."""
        if not self.selected_room_type:
            return
            
        mouse_pos = pygame.mouse.get_pos()
        world_pos = self.camera.screen_to_world(mouse_pos)
        screen_pos = self.camera.world_to_screen(world_pos)
        
        tile_size = self.camera.scaled_tile_size
        
        # Draw preview rectangle
        preview_surf = pygame.Surface((tile_size * 4, tile_size * 3), pygame.SRCALPHA)
        preview_surf.fill((100, 200, 100, 100))
        pygame.draw.rect(preview_surf, (100, 255, 100), (0, 0, tile_size * 4, tile_size * 3), 2)
        
        self.screen.blit(preview_surf, screen_pos)
        
        # Draw room type label
        font = pygame.font.Font(None, 20)
        label = font.render(self.selected_room_type, True, (255, 255, 255))
        self.screen.blit(label, (screen_pos[0], screen_pos[1] - 20))
            
    def _draw_ui(self) -> None:
        """Draw user interface."""
        # Draw day/night and season indicator
        if self.day_night:
            time_text = self.day_night.get_time_string()
            
            # Background panel - wider for season info
            panel_width = 200
            panel_surf = pygame.Surface((panel_width, 60), pygame.SRCALPHA)
            panel_surf.fill((0, 0, 0, 150))
            self.screen.blit(panel_surf, (self.width // 2 - panel_width // 2, 5))
            
            # Time text
            text = self.font_medium.render(time_text, True, (255, 255, 255))
            text_rect = text.get_rect(center=(self.width // 2, 20))
            self.screen.blit(text, text_rect)
            
            # Season info
            if self.season_manager:
                season_info = self.season_manager.get_info()
                season_text = f"{season_info['season']} | {season_info['temperature']}"
                text = self.font_small.render(season_text, True, (200, 200, 200))
                text_rect = text.get_rect(center=(self.width // 2, 42))
                self.screen.blit(text, text_rect)
                
                # Weather indicator
                weather_text = season_info['weather']
                if season_info['is_raining']:
                    weather_text = "🌧 " + weather_text
                elif season_info['is_snowing']:
                    weather_text = "❄ " + weather_text
                text = self.font_small.render(weather_text, True, (180, 200, 220))
                text_rect = text.get_rect(center=(self.width // 2, 58))
                self.screen.blit(text, text_rect)
        
        # Draw simulation speed
        speed_text = f"Скорость: {self.simulation_speed:.1f}x"
        text = self.font_small.render(speed_text, True, (200, 200, 200))
        self.screen.blit(text, (self.width // 2 - 40, 70))
        
        # Draw enemy colony info
        if self.enemy_colony_manager and self.enemy_colony_manager.colony_count > 0:
            self._draw_enemy_colony_info()
            
        # Draw level indicator
        if self.world:
            level_name = "Поверхность" if self.world.current_level == 0 else f"Уровень {self.world.current_level}"
            text = self.font_medium.render(level_name, True, (255, 255, 255))
            self.screen.blit(text, (self.width - 150, 60))
            
        # Draw all UI components
        self.ui_manager.draw(self.screen)
    
    def _draw_enemy_colony_info(self) -> None:
        """Draw enemy colony information panel."""
        if not self.enemy_colony_manager:
            return
            
        # Panel position
        panel_x = 10
        panel_y = 100
        panel_width = 180
        panel_height = 30 + self.enemy_colony_manager.colony_count * 25
        
        # Draw panel background
        panel_surf = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        panel_surf.fill((50, 0, 0, 180))
        pygame.draw.rect(panel_surf, (150, 50, 50), (0, 0, panel_width, panel_height), 2)
        self.screen.blit(panel_surf, (panel_x, panel_y))
        
        # Title
        title = self.font_small.render("Вражеские колонии:", True, (255, 150, 150))
        self.screen.blit(title, (panel_x + 5, panel_y + 5))
        
        # Colony info
        y_offset = panel_y + 25
        for colony_info in self.enemy_colony_manager.get_info():
            if colony_info['is_alive']:
                color = colony_info['color']
                status = colony_info['state']
                pop = colony_info['population']
                text = f"• {status}: {pop} муравьёв"
                colony_text = self.font_small.render(text, True, color)
                self.screen.blit(colony_text, (panel_x + 10, y_offset))
                y_offset += 20
        
    def _draw_debug(self) -> None:
        """Draw debug information."""
        profiler = get_profiler()
        
        # FPS and frame time
        fps = int(self.clock.get_fps())
        profiler_fps = profiler.get_fps()
        frame_time = profiler.get_frame_time()
        fps_text = self.font_small.render(f"FPS: {fps} (Profiler: {profiler_fps:.1f})", True, (255, 255, 0))
        self.screen.blit(fps_text, (self.width - 250, 100))
        
        frame_text = self.font_small.render(f"Frame: {frame_time*1000:.2f}ms", True, (255, 255, 0))
        self.screen.blit(frame_text, (self.width - 150, 120))
        
        # Camera position
        if self.camera:
            cam_text = self.font_small.render(
                f"Camera: ({self.camera.x:.1f}, {self.camera.y:.1f}) Zoom: {self.camera.zoom:.2f}",
                True, (255, 255, 0)
            )
            self.screen.blit(cam_text, (self.width - 300, 140))
            
        # Pheromone count
        if self.colony:
            p_count = self.colony.pheromone_manager.get_total_pheromones()
            p_text = self.font_small.render(f"Pheromones: {p_count}", True, (255, 255, 0))
            self.screen.blit(p_text, (self.width - 150, 160))
            
        # Enemy count
        if self.enemy_manager:
            e_text = self.font_small.render(f"Enemies: {self.enemy_manager.enemy_count}", True, (255, 255, 0))
            self.screen.blit(e_text, (self.width - 150, 180))
        
        # Ant count by state
        if self.colony:
            states = {}
            for ant in self.colony.ant_manager.ants:
                state_name = ant.state.name
                states[state_name] = states.get(state_name, 0) + 1
                
            y = 200
            for state, count in states.items():
                text = self.font_small.render(f"{state}: {count}", True, (255, 255, 0))
                self.screen.blit(text, (self.width - 150, y))
                y += 20
        
        # Performance breakdown
        y = 100
        metrics = profiler.get_metrics_dict()
        if metrics['systems']:
            perf_title = self.font_small.render("Performance (ms):", True, (0, 255, 255))
            self.screen.blit(perf_title, (10, y))
            y += 20
            for name, data in sorted(metrics['systems'].items(), key=lambda x: x[1]['avg_ms'], reverse=True)[:8]:
                text = self.font_small.render(f"  {name}: {data['avg_ms']:.2f}", True, (200, 200, 200))
                self.screen.blit(text, (10, y))
                y += 18
        
    def _draw_pause_overlay(self) -> None:
        """Draw pause menu overlay."""
        # Semi-transparent overlay
        overlay = pygame.Surface((self.width, self.height))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(128)
        self.screen.blit(overlay, (0, 0))
        
        # Pause text
        pause_text = self.font_large.render("ПАУЗА", True, (255, 255, 255))
        pause_rect = pause_text.get_rect(center=(self.width // 2, 
                                                   self.height // 2 - 50))
        self.screen.blit(pause_text, pause_rect)
        
        # Resume instruction
        resume_text = self.font_medium.render("Нажмите ESC для продолжения", True, (200, 200, 200))
        resume_rect = resume_text.get_rect(center=(self.width // 2, 
                                                     self.height // 2 + 20))
        self.screen.blit(resume_text, resume_rect)
        
        # Settings hint
        settings_text = self.font_small.render("S - Настройки", True, (150, 150, 150))
        settings_rect = settings_text.get_rect(center=(self.width // 2, 
                                                        self.height // 2 + 60))
        self.screen.blit(settings_text, settings_rect)
        
    def run(self) -> None:
        """Main game loop."""
        while self.running:
            dt = self.clock.tick(self.fps) / 1000.0  # Convert to seconds
            
            self.handle_events()
            self.update(dt)
            self.draw()
            
        self._cleanup()
        
    def _cleanup(self) -> None:
        """Clean up resources before exit."""
        self.renderer.clear_caches()
        pygame.quit()
        sys.exit()
