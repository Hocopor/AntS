"""
Core Module - Game core functionality

Note: Import specific modules directly to avoid circular imports.
"""

# Only export config which has no dependencies
from core.config import GameConfig, get_config, update_config

__all__ = [
    'GameConfig', 'get_config', 'update_config'
]

# Lazy imports for game and input_handler
def get_game():
    from core.game import Game, GameState
    return Game, GameState

def get_input_handler():
    from core.input_handler import InputHandler
    return InputHandler
