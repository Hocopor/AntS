"""
Ant Colony Simulator - Main Entry Point
2D ant hill simulator with Pygame
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.game import Game


def main():
    """Main entry point for the game."""
    game = Game(width=1280, height=720, fps=60)
    game.run()


if __name__ == "__main__":
    main()
