"""
Season System Module - Seasonal changes affecting the world
"""

from dataclasses import dataclass, field
from typing import Tuple, Dict, List, Optional
from enum import Enum, auto
import random

from core.config import get_config


class Season(Enum):
    """Seasons of the year."""
    SPRING = auto()
    SUMMER = auto()
    AUTUMN = auto()
    WINTER = auto()


@dataclass
class SeasonConfig:
    """Configuration for a single season."""
    name: str
    temperature_base: float  # Base temperature in Celsius
    temperature_variance: float  # Random variance
    food_availability: float  # Multiplier for food spawning (0.0 - 2.0)
    water_availability: float  # Multiplier for water/puddles
    enemy_activity: float  # Multiplier for enemy spawn rate
    ant_activity_modifier: float  # Modifier for ant speed/activity
    rain_chance: float  # Chance of rain per update
    snow_chance: float  # Chance of snow per update
    ambient_color: Tuple[int, int, int]  # Base ambient color
    ground_color: Tuple[int, int, int]  # Ground tint
    foliage_colors: List[Tuple[int, int, int]]  # Colors for plants
    
    # Visual effects
    has_flowers: bool = False
    has_leaves: bool = False
    has_snow: bool = False
    has_rain: bool = False


# Default season configurations
SEASON_CONFIGS: Dict[Season, SeasonConfig] = {
    Season.SPRING: SeasonConfig(
        name="Весна",
        temperature_base=15.0,
        temperature_variance=5.0,
        food_availability=1.2,
        water_availability=1.5,  # Spring rains
        enemy_activity=1.0,
        ant_activity_modifier=1.0,
        rain_chance=0.02,
        snow_chance=0.0,
        ambient_color=(200, 230, 200),
        ground_color=(120, 180, 80),
        foliage_colors=[(255, 182, 193), (255, 218, 185), (144, 238, 144)],
        has_flowers=True,
        has_leaves=True,
        has_rain=True
    ),
    Season.SUMMER: SeasonConfig(
        name="Лето",
        temperature_base=28.0,
        temperature_variance=8.0,
        food_availability=1.5,  # Abundant food
        water_availability=0.8,  # Drier
        enemy_activity=1.3,  # More predators active
        ant_activity_modifier=1.2,  # High activity
        rain_chance=0.01,
        snow_chance=0.0,
        ambient_color=(255, 255, 200),
        ground_color=(180, 200, 80),
        foliage_colors=[(34, 139, 34), (50, 205, 50), (0, 128, 0)],
        has_flowers=True,
        has_leaves=True,
        has_rain=False
    ),
    Season.AUTUMN: SeasonConfig(
        name="Осень",
        temperature_base=12.0,
        temperature_variance=7.0,
        food_availability=1.0,
        water_availability=1.2,
        enemy_activity=0.8,
        ant_activity_modifier=0.9,
        rain_chance=0.03,
        snow_chance=0.005,
        ambient_color=(255, 200, 150),
        ground_color=(180, 140, 60),
        foliage_colors=[(255, 140, 0), (255, 69, 0), (178, 34, 34), (255, 215, 0)],
        has_flowers=False,
        has_leaves=True,
        has_rain=True
    ),
    Season.WINTER: SeasonConfig(
        name="Зима",
        temperature_base=-5.0,
        temperature_variance=10.0,
        food_availability=0.3,  # Very scarce
        water_availability=0.5,  # Frozen water
        enemy_activity=0.3,  # Most predators hibernate
        ant_activity_modifier=0.4,  # Low activity, stay warm
        rain_chance=0.0,
        snow_chance=0.04,
        ambient_color=(200, 210, 230),
        ground_color=(240, 248, 255),
        foliage_colors=[(255, 255, 255)],
        has_flowers=False,
        has_leaves=False,
        has_snow=True,
        has_rain=False
    )
}


@dataclass
class WeatherEffect:
    """Represents an active weather effect."""
    effect_type: str  # 'rain', 'snow', 'storm'
    intensity: float  # 0.0 - 1.0
    duration: float  # Remaining duration in seconds
    position: Optional[Tuple[float, float]] = None
    
    def update(self, dt: float) -> bool:
        """Update weather effect. Returns False when expired."""
        self.duration -= dt
        return self.duration > 0


@dataclass
class SeasonManager:
    """
    Manages seasonal changes and their effects on the world.
    
    Handles:
    - Season progression
    - Temperature changes
    - Weather effects
    - Resource availability
    - Visual changes
    
    Attributes:
        current_season: Current season
        day_in_season: Current day within the season
        days_per_season: Days before season changes
        current_temperature: Current temperature in Celsius
        weather_effects: Active weather effects
    """
    
    current_season: Season = Season.SPRING
    day_in_season: int = 0
    days_per_season: int = 10  # Game days per season
    current_temperature: float = 15.0
    weather_effects: List[WeatherEffect] = field(default_factory=list)
    
    # Accumulated time for day tracking
    _time_accumulator: float = 0.0
    _total_days: int = 0
    
    # Season transition progress (0.0 - 1.0)
    transition_progress: float = 0.0
    
    def update(self, dt: float, day_night_cycle=None) -> None:
        """
        Update season system.
        
        Args:
            dt: Delta time in seconds
            day_night_cycle: Day/night cycle for day tracking
        """
        config = get_config()
        day_night_config = config.day_night
        total_day_duration = day_night_config.day_duration + day_night_config.night_duration
        
        # Track time for day counting
        self._time_accumulator += dt
        
        # Check for new day
        if self._time_accumulator >= total_day_duration:
            self._time_accumulator -= total_day_duration
            self._total_days += 1
            self.day_in_season += 1
            
            # Check for season change
            if self.day_in_season >= self.days_per_season:
                self._advance_season()
        
        # Update transition progress
        self.transition_progress = self.day_in_season / self.days_per_season
        
        # Update temperature
        self._update_temperature(dt)
        
        # Update weather effects
        self._update_weather(dt)
        
        # Random weather events
        self._check_weather_events(dt)
    
    def _advance_season(self) -> None:
        """Advance to the next season."""
        self.day_in_season = 0
        
        # Cycle through seasons
        seasons = list(Season)
        current_index = seasons.index(self.current_season)
        next_index = (current_index + 1) % len(seasons)
        self.current_season = seasons[next_index]
    
    def _update_temperature(self, dt: float) -> None:
        """Update temperature based on season and time of day."""
        season_config = SEASON_CONFIGS[self.current_season]
        
        # Base temperature from season
        base_temp = season_config.temperature_base
        
        # Add random variance
        variance = season_config.temperature_variance * (random.random() * 2 - 1)
        
        # Smooth temperature changes
        target_temp = base_temp + variance
        self.current_temperature += (target_temp - self.current_temperature) * dt * 0.1
    
    def _update_weather(self, dt: float) -> None:
        """Update active weather effects."""
        # Update existing effects
        expired = [effect for effect in self.weather_effects 
                   if not effect.update(dt)]
        
        # Remove expired effects
        for effect in expired:
            self.weather_effects.remove(effect)
    
    def _check_weather_events(self, dt: float) -> None:
        """Check for random weather events."""
        season_config = SEASON_CONFIGS[self.current_season]
        
        # Check for rain
        if season_config.rain_chance > 0 and random.random() < season_config.rain_chance * dt:
            self._start_rain()
        
        # Check for snow
        if season_config.snow_chance > 0 and random.random() < season_config.snow_chance * dt:
            self._start_snow()
    
    def _start_rain(self) -> None:
        """Start a rain event."""
        duration = random.uniform(10.0, 30.0)
        intensity = random.uniform(0.3, 1.0)
        self.weather_effects.append(
            WeatherEffect('rain', intensity, duration)
        )
    
    def _start_snow(self) -> None:
        """Start a snow event."""
        duration = random.uniform(15.0, 45.0)
        intensity = random.uniform(0.3, 0.8)
        self.weather_effects.append(
            WeatherEffect('snow', intensity, duration)
        )
    
    @property
    def season_config(self) -> SeasonConfig:
        """Get current season configuration."""
        return SEASON_CONFIGS[self.current_season]
    
    @property
    def food_availability(self) -> float:
        """Get current food availability multiplier."""
        return self.season_config.food_availability
    
    @property
    def water_availability(self) -> float:
        """Get current water availability multiplier."""
        return self.season_config.water_availability
    
    @property
    def enemy_activity(self) -> float:
        """Get current enemy activity multiplier."""
        return self.season_config.enemy_activity
    
    @property
    def ant_activity_modifier(self) -> float:
        """Get current ant activity modifier."""
        # Reduce activity in cold temperatures
        temp_modifier = 1.0
        if self.current_temperature < 10:
            temp_modifier = 0.5 + (self.current_temperature / 20)
        elif self.current_temperature < 0:
            temp_modifier = 0.2
        
        return self.season_config.ant_activity_modifier * temp_modifier
    
    @property
    def is_winter(self) -> bool:
        """Check if it's winter."""
        return self.current_season == Season.WINTER
    
    @property
    def is_spring(self) -> bool:
        """Check if it's spring."""
        return self.current_season == Season.SPRING
    
    @property
    def is_summer(self) -> bool:
        """Check if it's summer."""
        return self.current_season == Season.SUMMER
    
    @property
    def is_autumn(self) -> bool:
        """Check if it's autumn."""
        return self.current_season == Season.AUTUMN
    
    @property
    def is_raining(self) -> bool:
        """Check if it's currently raining."""
        return any(e.effect_type == 'rain' for e in self.weather_effects)
    
    @property
    def is_snowing(self) -> bool:
        """Check if it's currently snowing."""
        return any(e.effect_type == 'snow' for e in self.weather_effects)
    
    @property
    def is_cold(self) -> bool:
        """Check if temperature is cold (< 10°C)."""
        return self.current_temperature < 10.0
    
    @property
    def is_freezing(self) -> bool:
        """Check if temperature is below freezing."""
        return self.current_temperature < 0.0
    
    def get_season_name(self) -> str:
        """Get localized season name."""
        return self.season_config.name
    
    def get_temperature_string(self) -> str:
        """Get temperature as a string."""
        return f"{self.current_temperature:.1f}°C"
    
    def get_weather_string(self) -> str:
        """Get current weather description."""
        if self.is_snowing:
            return "Снег"
        elif self.is_raining:
            return "Дождь"
        elif self.is_freezing:
            return "Мороз"
        elif self.is_cold:
            return "Холодно"
        elif self.current_temperature > 25:
            return "Жарко"
        else:
            return "Ясно"
    
    def get_ambient_color(self) -> Tuple[int, int, int]:
        """Get current ambient color for rendering."""
        return self.season_config.ambient_color
    
    def get_ground_color(self) -> Tuple[int, int, int]:
        """Get current ground tint for rendering."""
        return self.season_config.ground_color
    
    def get_info(self) -> Dict:
        """Get season information for UI."""
        return {
            'season': self.get_season_name(),
            'temperature': self.get_temperature_string(),
            'weather': self.get_weather_string(),
            'day': self.day_in_season + 1,
            'total_days': self.days_per_season,
            'food_availability': f"{self.food_availability:.0%}",
            'ant_activity': f"{self.ant_activity_modifier:.0%}",
            'is_winter': self.is_winter,
            'is_raining': self.is_raining,
            'is_snowing': self.is_snowing
        }
    
    def get_resource_spawn_modifier(self, resource_type: str) -> float:
        """
        Get spawn modifier for a resource type.
        
        Args:
            resource_type: 'food' or 'water'
            
        Returns:
            Spawn rate multiplier
        """
        if resource_type == 'food':
            return self.food_availability
        elif resource_type == 'water':
            return self.water_availability
        return 1.0
    
    def should_hibernate(self) -> bool:
        """Check if ants should reduce activity significantly."""
        return self.is_winter and self.current_temperature < 0
    
    def get_metabolism_modifier(self) -> float:
        """
        Get metabolism modifier based on temperature.
        
        Cold temperatures slow metabolism (ants need less food).
        Hot temperatures increase metabolism.
        """
        if self.current_temperature < 0:
            return 0.3  # Very slow metabolism in freezing
        elif self.current_temperature < 10:
            return 0.5 + (self.current_temperature / 20)
        elif self.current_temperature > 30:
            return 1.3  # Higher metabolism in heat
        else:
            return 1.0
