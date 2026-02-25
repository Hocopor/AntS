"""
Input Handler Module - Processes user input
"""

import pygame
from typing import Optional, Tuple, Set, TYPE_CHECKING, Callable, Dict

if TYPE_CHECKING:
    from world.camera import Camera


class InputHandler:
    """
    Handles user input (mouse and keyboard).
    
    Processes input events and translates them into game actions.
    Supports:
    - Keyboard camera movement (WASD/Arrows)
    - Mouse edge scrolling
    - Mouse wheel zoom
    - Click selection
    - Hotkeys
    """
    
    def __init__(self):
        """Initialize the input handler."""
        self.mouse_pos = (0, 0)
        self.mouse_buttons = [False, False, False]  # Left, Middle, Right
        
        # Key states
        self.keys_pressed: Set[int] = set()
        self.keys_just_pressed: Set[int] = set()
        self.keys_just_released: Set[int] = set()
        
        # Camera control
        self.camera_move_speed = 300.0  # Pixels per second
        self.edge_scroll_zone = 50  # Pixels from edge to trigger scroll
        self.edge_scroll_enabled = True
        self.edge_scroll_speed = 0.7  # Multiplier for edge scroll speed
        
        # Callbacks
        self._callbacks: Dict[str, Callable] = {}
        
        # Key bindings
        self.key_bindings = {
            'move_up': [pygame.K_w, pygame.K_UP],
            'move_down': [pygame.K_s, pygame.K_DOWN],
            'move_left': [pygame.K_a, pygame.K_LEFT],
            'move_right': [pygame.K_d, pygame.K_RIGHT],
            'zoom_in': [pygame.K_EQUALS, pygame.K_PLUS],
            'zoom_out': [pygame.K_MINUS],
            'cancel': [pygame.K_ESCAPE],
            'confirm': [pygame.K_RETURN, pygame.K_SPACE],
        }
        
    def register_callback(self, action: str, callback: Callable) -> None:
        """Register a callback for an action."""
        self._callbacks[action] = callback
        
    def handle_event(self, event: pygame.event.Event) -> None:
        """
        Handle a pygame event.
        
        Args:
            event: Pygame event to process
        """
        if event.type == pygame.KEYDOWN:
            self.keys_pressed.add(event.key)
            self.keys_just_pressed.add(event.key)
            
        elif event.type == pygame.KEYUP:
            self.keys_pressed.discard(event.key)
            self.keys_just_released.add(event.key)
            
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button <= 3:
                self.mouse_buttons[event.button - 1] = True
                
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button <= 3:
                self.mouse_buttons[event.button - 1] = False
                
        elif event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            
    def handle_mouse_click(self, event: pygame.event.Event, 
                          camera: Optional['Camera'] = None) -> Tuple[int, int]:
        """
        Handle mouse click events.
        
        Args:
            event: Pygame mouse event
            camera: Camera instance for world coordinate conversion
            
        Returns:
            World coordinates of click
        """
        if event.button == 1:  # Left click
            self.mouse_buttons[0] = True
            if camera:
                return camera.screen_to_world(event.pos)
        elif event.button == 3:  # Right click
            self.mouse_buttons[2] = True
            
        return (0, 0)
            
    def handle_mouse_release(self, event: pygame.event.Event) -> None:
        """
        Handle mouse release events.
        
        Args:
            event: Pygame mouse event
        """
        if event.button == 1:
            self.mouse_buttons[0] = False
        elif event.button == 3:
            self.mouse_buttons[2] = False
            
    def get_world_mouse_pos(self, camera: 'Camera') -> Tuple[int, int]:
        """
        Get mouse position in world coordinates.
        
        Args:
            camera: Camera instance
            
        Returns:
            World coordinates of mouse position
        """
        screen_pos = pygame.mouse.get_pos()
        return camera.screen_to_world(screen_pos)
        
    def get_camera_movement(self, screen_width: int, screen_height: int,
                           dt: float) -> Tuple[float, float]:
        """
        Calculate camera movement from keyboard and mouse.
        
        Args:
            screen_width: Screen width in pixels
            screen_height: Screen height in pixels
            dt: Delta time in seconds
            
        Returns:
            Tuple of (dx, dy) movement in pixels
        """
        dx = 0.0
        dy = 0.0
        
        # Keyboard movement - check all directions
        moving_up = False
        moving_down = False
        moving_left = False
        moving_right = False
        
        for key in self.key_bindings['move_up']:
            if key in self.keys_pressed:
                moving_up = True
                break
                
        for key in self.key_bindings['move_down']:
            if key in self.keys_pressed:
                moving_down = True
                break
                
        for key in self.key_bindings['move_left']:
            if key in self.keys_pressed:
                moving_left = True
                break
                
        for key in self.key_bindings['move_right']:
            if key in self.keys_pressed:
                moving_right = True
                break
        
        # Apply keyboard movement
        if moving_up:
            dy -= self.camera_move_speed * dt
        if moving_down:
            dy += self.camera_move_speed * dt
        if moving_left:
            dx -= self.camera_move_speed * dt
        if moving_right:
            dx += self.camera_move_speed * dt
        
        # Normalize diagonal movement
        if dx != 0 and dy != 0:
            diagonal_factor = 0.707  # 1/sqrt(2)
            dx *= diagonal_factor
            dy *= diagonal_factor
        
        # Mouse edge scrolling with acceleration
        if self.edge_scroll_enabled:
            mx, my = self.mouse_pos
            edge_dx = 0.0
            edge_dy = 0.0
            
            # Left edge with acceleration
            if mx < self.edge_scroll_zone:
                edge_factor = 1.0 - (mx / self.edge_scroll_zone)
                edge_dx = -self.camera_move_speed * self.edge_scroll_speed * edge_factor
            # Right edge with acceleration
            elif mx > screen_width - self.edge_scroll_zone:
                edge_factor = 1.0 - ((screen_width - mx) / self.edge_scroll_zone)
                edge_dx = self.camera_move_speed * self.edge_scroll_speed * edge_factor
                
            # Top edge with acceleration
            if my < self.edge_scroll_zone:
                edge_factor = 1.0 - (my / self.edge_scroll_zone)
                edge_dy = -self.camera_move_speed * self.edge_scroll_speed * edge_factor
            # Bottom edge with acceleration
            elif my > screen_height - self.edge_scroll_zone:
                edge_factor = 1.0 - ((screen_height - my) / self.edge_scroll_zone)
                edge_dy = self.camera_move_speed * self.edge_scroll_speed * edge_factor
            
            # Add edge movement
            dx += edge_dx * dt
            dy += edge_dy * dt
        
        return (dx, dy)
        
    def is_action_pressed(self, action: str) -> bool:
        """Check if an action's key is currently pressed."""
        keys = self.key_bindings.get(action, [])
        return any(k in self.keys_pressed for k in keys)
        
    def is_action_just_pressed(self, action: str) -> bool:
        """Check if an action's key was just pressed this frame."""
        keys = self.key_bindings.get(action, [])
        return any(k in self.keys_just_pressed for k in keys)
        
    def is_action_just_released(self, action: str) -> bool:
        """Check if an action's key was just released this frame."""
        keys = self.key_bindings.get(action, [])
        return any(k in self.keys_just_released for k in keys)
        
    def is_mouse_button_pressed(self, button: int) -> bool:
        """Check if a mouse button is pressed (1=left, 2=middle, 3=right)."""
        if 1 <= button <= 3:
            return self.mouse_buttons[button - 1]
        return False
        
    def clear_frame_state(self) -> None:
        """Clear just pressed/released states. Call at end of frame."""
        self.keys_just_pressed.clear()
        self.keys_just_released.clear()
        
    def update(self, camera: 'Camera', screen_width: int, screen_height: int,
              dt: float) -> None:
        """
        Update camera based on input.
        
        Args:
            camera: Camera to update
            screen_width: Screen width
            screen_height: Screen height
            dt: Delta time
        """
        dx, dy = self.get_camera_movement(screen_width, screen_height, dt)
        
        # Apply movement to camera
        camera.x += dx / camera.zoom
        camera.y += dy / camera.zoom
        
        # Handle zoom via keyboard
        if self.is_action_just_pressed('zoom_in'):
            camera.zoom_in()
        if self.is_action_just_pressed('zoom_out'):
            camera.zoom_out()
            
    @property
    def left_click(self) -> bool:
        """Check if left mouse button is pressed."""
        return self.mouse_buttons[0]
        
    @property
    def right_click(self) -> bool:
        """Check if right mouse button is pressed."""
        return self.mouse_buttons[2]
        
    @property
    def middle_click(self) -> bool:
        """Check if middle mouse button is pressed."""
        return self.mouse_buttons[1]


class InputManager:
    """
    Singleton-style input manager for global input state.
    """
    
    _instance: Optional['InputManager'] = None
    
    def __init__(self):
        """Initialize input manager."""
        if InputManager._instance is not None:
            raise RuntimeError("Use InputManager.get_instance()")
            
        InputManager._instance = self
        self.handler = InputHandler()
        
    @classmethod
    def get_instance(cls) -> 'InputManager':
        """Get the singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
    @classmethod
    def handle_event(cls, event: pygame.event.Event) -> None:
        """Handle an event through the singleton."""
        cls.get_instance().handler.handle_event(event)
        
    @classmethod
    def clear_frame(cls) -> None:
        """Clear frame state through the singleton."""
        cls.get_instance().handler.clear_frame_state()
