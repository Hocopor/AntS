"""
Day/Night Cycle Module - Time-based game mechanics
"""

from dataclasses import dataclass
from typing import Tuple
from enum import Enum, auto

from core.config import get_config


class TimeOfDay(Enum):
    """Time periods in the game."""
    DAWN = auto()
    DAY = auto()
    DUSK = auto()
    NIGHT = auto()


@dataclass
class DayNightCycle:
    """
    Manages the day/night cycle.
    
    Affects:
    - Ant activity levels
    - Enemy spawn rates
    - Visual ambiance
    
    Attributes:
        time: Current time in cycle (0 to total_cycle_duration)
        cycle_count: Number of completed cycles
    """
    
    time: float = 0.0
    cycle_count: int = 0
    
    def update(self, dt: float) -> None:
        """
        Update the time cycle.
        
        Args:
            dt: Delta time in seconds
        """
        config = get_config().day_night
        total_duration = config.day_duration + config.night_duration
        
        self.time += dt
        
        # Check for cycle completion
        while self.time >= total_duration:
            self.time -= total_duration
            self.cycle_count += 1
    
    @property
    def time_of_day(self) -> TimeOfDay:
        """Get current time of day."""
        config = get_config().day_night
        day_duration = config.day_duration
        night_duration = config.night_duration
        total_duration = day_duration + night_duration
        
        # Dawn: first 10% of day
        if self.time < day_duration * 0.1:
            return TimeOfDay.DAWN
        # Day: 10% to 90% of day duration
        elif self.time < day_duration * 0.9:
            return TimeOfDay.DAY
        # Dusk: last 10% of day
        elif self.time < day_duration:
            return TimeOfDay.DUSK
        # Night: after day duration
        else:
            return TimeOfDay.NIGHT
    
    @property
    def is_day(self) -> bool:
        """Check if it's daytime."""
        return self.time_of_day in (TimeOfDay.DAWN, TimeOfDay.DAY, TimeOfDay.DUSK)
    
    @property
    def is_night(self) -> bool:
        """Check if it's nighttime."""
        return self.time_of_day == TimeOfDay.NIGHT
    
    @property
    def activity_modifier(self) -> float:
        """Get activity modifier based on time of day."""
        config = get_config().day_night
        
        if self.is_day:
            return config.day_activity_modifier
        else:
            return config.night_activity_modifier
    
    @property
    def enemy_spawn_chance(self) -> float:
        """Get enemy spawn chance based on time of day."""
        config = get_config().day_night
        
        if self.is_day:
            return config.enemy_day_spawn_chance
        else:
            return config.enemy_night_spawn_chance
    
    @property
    def ambient_color(self) -> Tuple[int, int, int]:
        """Get ambient light color for rendering."""
        config = get_config().day_night
        tod = self.time_of_day
        
        if tod == TimeOfDay.DAY:
            return config.day_ambient
        elif tod == TimeOfDay.NIGHT:
            return config.night_ambient
        elif tod == TimeOfDay.DAWN:
            # Transition from night to day
            return self._blend_colors(config.night_ambient, config.day_ambient, 0.5)
        else:  # DUSK
            # Transition from day to night
            return self._blend_colors(config.day_ambient, config.night_ambient, 0.5)
    
    def _blend_colors(self, color1: Tuple[int, int, int], 
                      color2: Tuple[int, int, int], 
                      factor: float) -> Tuple[int, int, int]:
        """Blend two colors together."""
        return tuple(int(c1 + (c2 - c1) * factor) for c1, c2 in zip(color1, color2))
    
    @property
    def day_progress(self) -> float:
        """Get progress through current day (0.0 to 1.0)."""
        config = get_config().day_night
        total_duration = config.day_duration + config.night_duration
        return self.time / total_duration
    
    def get_time_string(self) -> str:
        """Get human-readable time string."""
        tod = self.time_of_day
        if tod == TimeOfDay.DAWN:
            return "Рассвет"
        elif tod == TimeOfDay.DAY:
            return "День"
        elif tod == TimeOfDay.DUSK:
            return "Закат"
        else:
            return "Ночь"
