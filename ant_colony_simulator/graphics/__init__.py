"""
Graphics Module - Visual rendering and UI components

This module provides:
- Procedural sprite generation for tiles and entities
- Animation system for ants and effects
- Particle system for visual feedback
- UI components (panels, buttons, minimap, etc.)
- Main game renderer with optimizations
"""

from graphics.sprites import (
    SpriteGenerator,
    get_sprite_generator,
)

from graphics.animation import (
    Animation,
    AnimationManager,
    AnimationType,
    Frame,
    Particle,
    ParticleSystem,
    PheromoneRenderer,
    PheromoneVisual,
)

from graphics.ui import (
    Button,
    ContextMenu,
    Label,
    LevelSelector,
    MiniMap,
    Panel,
    ProgressBar,
    SelectionInfo,
    SettingsPanel,
    StatDisplay,
    ToolBar,
    UIAlignment,
    UIElement,
    UIManager,
)

from graphics.renderer import (
    AntRenderer,
    EnemyRenderer,
    GameRenderer,
    PheromoneVisualizer,
    RenderConfig,
    WorldRenderer,
)

__all__ = [
    # Sprites
    'SpriteGenerator',
    'get_sprite_generator',
    
    # Animation
    'Animation',
    'AnimationManager',
    'AnimationType',
    'Frame',
    'Particle',
    'ParticleSystem',
    'PheromoneRenderer',
    'PheromoneVisual',
    
    # UI
    'Button',
    'ContextMenu',
    'Label',
    'LevelSelector',
    'MiniMap',
    'Panel',
    'ProgressBar',
    'SelectionInfo',
    'SettingsPanel',
    'StatDisplay',
    'ToolBar',
    'UIAlignment',
    'UIElement',
    'UIManager',
    
    # Renderer
    'AntRenderer',
    'EnemyRenderer',
    'GameRenderer',
    'PheromoneVisualizer',
    'RenderConfig',
    'WorldRenderer',
]
