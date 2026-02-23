"""
Configuration Module - Game parameters and settings
"""

from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class AntConfig:
    """Configuration for ant behavior and needs."""
    
    # Hunger and thirst rates
    hunger_rate: float = 0.5  # Hunger increase per second
    thirst_rate: float = 0.7  # Thirst increase per second
    critical_hunger: float = 80.0  # Health damage starts
    critical_thirst: float = 80.0
    
    # Health and damage
    health_damage_starving: int = 1
    health_damage_dehydrated: int = 2
    
    # Worker specific
    worker_speed: float = 2.5
    worker_health: int = 80
    worker_dig_power: int = 1
    worker_carry_capacity: int = 10
    worker_dig_energy_cost: float = 5.0
    
    # Soldier specific
    soldier_speed: float = 2.0
    soldier_health: int = 150
    soldier_attack_power: int = 20
    soldier_attack_range: float = 1.5
    soldier_attack_energy_cost: float = 10.0
    soldier_patrol_radius: int = 5
    
    # Nurse specific
    nurse_speed: float = 1.8
    nurse_health: int = 60
    nurse_max_care_count: int = 5
    
    # Queen specific
    queen_speed: float = 0.5
    queen_health: int = 200
    queen_egg_lay_rate: float = 0.02  # Eggs per second
    queen_max_eggs_at_once: int = 10
    queen_egg_energy_cost: float = 10.0
    queen_egg_hunger_cost: float = 5.0
    queen_egg_thirst_cost: float = 3.0


@dataclass
class PheromoneConfig:
    """Configuration for pheromone system."""
    
    # Decay rates (per second)
    home_decay_rate: float = 0.02
    food_decay_rate: float = 0.03
    fear_decay_rate: float = 0.08
    interaction_decay_rate: float = 0.04
    
    # Diffusion rates
    home_diffusion_rate: float = 0.1
    food_diffusion_rate: float = 0.15
    fear_diffusion_rate: float = 0.3
    interaction_diffusion_rate: float = 0.05
    
    # Strength values
    home_deposit_strength: float = 0.3
    food_deposit_strength: float = 0.4
    fear_deposit_strength: float = 0.8
    interaction_deposit_strength: float = 0.2
    
    # Thresholds
    detection_threshold: float = 0.05  # Minimum strength to detect
    expired_threshold: float = 0.001
    
    # Update interval
    update_interval: float = 0.1  # Seconds between updates


@dataclass
class WorldConfig:
    """Configuration for world generation and behavior."""
    
    # Chunk settings
    chunk_size: int = 64
    
    # Generation
    surface_scale: float = 0.02
    cave_scale: float = 0.05
    resource_chance: float = 0.02
    
    # Tile hardness
    dirt_hardness: int = 3
    stone_hardness: int = -1  # Indestructible
    
    # Resources
    food_amount_min: int = 30
    food_amount_max: int = 80
    water_amount_min: int = 50
    water_amount_max: int = 100
    
    # Surface objects
    obstacle_chance: float = 0.03  # Stones, roots
    enemy_chance: float = 0.01  # Enemies on surface
    
    # Chunk loading
    keep_radius: int = 4  # Chunks to keep loaded around camera


@dataclass
class RoomConfig:
    """Configuration for room system."""
    
    # Room sizes
    warehouse_width: int = 8
    warehouse_height: int = 6
    warehouse_capacity: int = 200
    
    nursery_width: int = 6
    nursery_height: int = 6
    nursery_capacity: int = 50
    
    queen_chamber_width: int = 8
    queen_chamber_height: int = 8
    queen_chamber_capacity: int = 100
    
    barracks_width: int = 6
    barracks_height: int = 4
    barracks_capacity: int = 30
    
    # Auto-expansion thresholds
    warehouse_expand_threshold: float = 0.9  # Expand when 90% full
    nursery_need_threshold: int = 10  # Need nursery when 10+ eggs


@dataclass
class DayNightConfig:
    """Configuration for day/night cycle."""
    
    # Cycle duration (in game seconds)
    day_duration: float = 120.0  # 2 minutes per day
    night_duration: float = 60.0  # 1 minute per night
    
    # Activity modifiers
    day_activity_modifier: float = 1.0
    night_activity_modifier: float = 0.5
    
    # Enemy behavior
    enemy_day_spawn_chance: float = 0.001
    enemy_night_spawn_chance: float = 0.005
    
    # Colors
    day_ambient: tuple = (255, 255, 200)
    night_ambient: tuple = (100, 100, 150)


@dataclass
class EnemyConfig:
    """Configuration for enemy entities."""
    
    # Grasshopper
    grasshopper_health: int = 50
    grasshopper_speed: float = 3.0
    grasshopper_damage: int = 15
    grasshopper_range: float = 2.0
    
    # Centipede
    centipede_health: int = 80
    centipede_speed: float = 1.5
    centipede_damage: int = 25
    centipede_range: float = 1.5
    
    # Spider
    spider_health: int = 100
    spider_speed: float = 2.0
    spider_damage: int = 30
    spider_range: float = 2.5


@dataclass
class SeasonConfig:
    """Configuration for season system."""
    
    # Season duration
    days_per_season: int = 10  # Game days per season
    
    # Temperature settings
    base_temperature_spring: float = 15.0
    base_temperature_summer: float = 28.0
    base_temperature_autumn: float = 12.0
    base_temperature_winter: float = -5.0
    
    # Resource availability multipliers
    spring_food_multiplier: float = 1.2
    summer_food_multiplier: float = 1.5
    autumn_food_multiplier: float = 1.0
    winter_food_multiplier: float = 0.3
    
    # Weather chances
    spring_rain_chance: float = 0.02
    summer_rain_chance: float = 0.01
    autumn_rain_chance: float = 0.03
    winter_snow_chance: float = 0.04
    
    # Activity modifiers
    winter_ant_activity: float = 0.4
    summer_ant_activity: float = 1.2
    
    # Metabolism
    cold_metabolism_modifier: float = 0.5
    hot_metabolism_modifier: float = 1.3


@dataclass
class EnemyColonyConfig:
    """Configuration for enemy colonies."""
    
    # Colony limits
    max_enemy_colonies: int = 3
    min_distance_from_player: int = 80
    max_distance_from_player: int = 150
    
    # Starting population
    starting_workers_min: int = 2
    starting_workers_max: int = 5
    starting_soldiers_min: int = 1
    starting_soldiers_max: int = 3
    starting_nurses_min: int = 0
    starting_nurses_max: int = 2
    
    # AI settings
    base_aggressiveness: float = 0.5
    base_expansion_rate: float = 1.0
    base_target_population: int = 50
    
    # Combat
    combat_range: float = 2.0
    soldier_attack_power: int = 15
    
    # Difficulty scaling
    difficulty_min: float = 0.5
    difficulty_max: float = 1.5
    
    # Spawn timing
    spawn_cooldown_min: float = 60.0
    spawn_cooldown_max: float = 120.0


@dataclass
class GraphicsConfig:
    """Configuration for graphics and rendering."""
    
    # Tile settings
    tile_size: int = 16
    
    # Quality settings
    particle_quality: float = 1.0  # 0.5 = low, 1.0 = medium, 2.0 = high
    max_particles: int = 500
    
    # Visual effects
    show_pheromones: bool = True
    show_grid: bool = False
    show_paths: bool = False
    show_day_night_effects: bool = True
    show_season_effects: bool = True
    show_weather_effects: bool = True
    
    # Animation
    animation_speed: float = 1.0
    
    # Performance
    batch_rendering: bool = True
    chunk_caching: bool = True
    max_cache_size: int = 1000
    
    # UI settings
    ui_scale: float = 1.0
    show_minimap: bool = True
    show_toolbar: bool = True
    show_stats_panel: bool = True
    show_season_panel: bool = True
    show_enemy_colony_panel: bool = True


@dataclass
class GameConfig:
    """Main configuration container."""
    
    ant: AntConfig = field(default_factory=AntConfig)
    pheromone: PheromoneConfig = field(default_factory=PheromoneConfig)
    world: WorldConfig = field(default_factory=WorldConfig)
    room: RoomConfig = field(default_factory=RoomConfig)
    day_night: DayNightConfig = field(default_factory=DayNightConfig)
    enemy: EnemyConfig = field(default_factory=EnemyConfig)
    graphics: GraphicsConfig = field(default_factory=GraphicsConfig)
    season: SeasonConfig = field(default_factory=SeasonConfig)
    enemy_colony: EnemyColonyConfig = field(default_factory=EnemyColonyConfig)
    
    # Display settings
    screen_width: int = 1280
    screen_height: int = 720
    fps: int = 60
    tile_size: int = 16
    
    # Camera
    camera_scroll_speed: float = 300.0
    camera_zoom_min: float = 0.25
    camera_zoom_max: float = 4.0
    edge_scroll_zone: int = 50
    edge_scroll_enabled: bool = True
    
    # Debug
    debug_mode: bool = False
    show_pheromones: bool = False
    show_grid: bool = False


# Global configuration instance
CONFIG = GameConfig()


def get_config() -> GameConfig:
    """Get the global configuration instance."""
    return CONFIG


def update_config(**kwargs) -> None:
    """Update configuration values."""
    config = get_config()
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
