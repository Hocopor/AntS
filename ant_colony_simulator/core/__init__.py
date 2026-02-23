"""
Core Module - Game core functionality
"""

from core.game import Game, GameState
from core.input_handler import InputHandler
from core.config import GameConfig, get_config, update_config

__all__ = [
    'Game', 'GameState', 'InputHandler',
    'GameConfig', 'get_config', 'update_config'
]
