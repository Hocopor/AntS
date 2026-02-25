"""
Animation Module - Animation system for game entities
"""

import pygame
import math
import random
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
from enum import Enum


class AnimationType(Enum):
    """Types of animations."""
    IDLE = "idle"
    WALK = "walk"
    DIG = "dig"
    CARRY = "carry"
    ATTACK = "attack"
    DEATH = "death"


@dataclass
class Frame:
    """Single animation frame."""
    duration: float  # Duration in seconds
    offset_x: int = 0
    offset_y: int = 0
    scale: float = 1.0
    rotation: float = 0.0


@dataclass
class Animation:
    """Animation sequence."""
    name: str
    frames: List[Frame]
    loop: bool = True
    current_frame: int = 0
    frame_time: float = 0.0
    
    def update(self, dt: float) -> bool:
        """
        Update animation.
        
        Returns:
            True if animation completed (non-looping)
        """
        if not self.frames:
            return True
            
        self.frame_time += dt
        
        if self.frame_time >= self.frames[self.current_frame].duration:
            self.frame_time = 0.0
            self.current_frame += 1
            
            if self.current_frame >= len(self.frames):
                if self.loop:
                    self.current_frame = 0
                else:
                    self.current_frame = len(self.frames) - 1
                    return True
                    
        return False
        
    def reset(self) -> None:
        """Reset animation to start."""
        self.current_frame = 0
        self.frame_time = 0.0
        
    @property
    def current_frame_data(self) -> Frame:
        """Get current frame data."""
        if self.frames:
            return self.frames[self.current_frame]
        return Frame(duration=1.0)


class AnimationManager:
    """Manages animations for entities."""
    
    def __init__(self):
        """Initialize animation manager."""
        self._animations: Dict[str, Animation] = {}
        self._create_default_animations()
        
    def _create_default_animations(self) -> None:
        """Create default animation sequences."""
        # Idle animation - subtle breathing
        self._animations['idle'] = Animation(
            name='idle',
            frames=[
                Frame(duration=0.5, offset_y=0),
                Frame(duration=0.5, offset_y=1),
            ],
            loop=True
        )
        
        # Walk animation
        self._animations['walk'] = Animation(
            name='walk',
            frames=[
                Frame(duration=0.1, offset_y=0),
                Frame(duration=0.1, offset_y=-1),
                Frame(duration=0.1, offset_y=0),
                Frame(duration=0.1, offset_y=-1),
            ],
            loop=True
        )
        
        # Dig animation
        self._animations['dig'] = Animation(
            name='dig',
            frames=[
                Frame(duration=0.1, rotation=0),
                Frame(duration=0.1, rotation=10),
                Frame(duration=0.1, rotation=0),
                Frame(duration=0.1, rotation=-10),
            ],
            loop=True
        )
        
        # Carry animation
        self._animations['carry'] = Animation(
            name='carry',
            frames=[
                Frame(duration=0.15, offset_y=0),
                Frame(duration=0.15, offset_y=-1),
            ],
            loop=True
        )
        
        # Attack animation
        self._animations['attack'] = Animation(
            name='attack',
            frames=[
                Frame(duration=0.05, rotation=0),
                Frame(duration=0.05, rotation=15),
                Frame(duration=0.1, rotation=0),
            ],
            loop=False
        )
        
        # Death animation
        self._animations['death'] = Animation(
            name='death',
            frames=[
                Frame(duration=0.2, scale=1.0),
                Frame(duration=0.2, scale=0.8),
                Frame(duration=0.2, scale=0.6),
                Frame(duration=0.4, scale=0.4),
            ],
            loop=False
        )
        
    def get_animation(self, name: str) -> Animation:
        """Get a copy of an animation by name."""
        if name in self._animations:
            anim = self._animations[name]
            return Animation(
                name=anim.name,
                frames=anim.frames.copy(),
                loop=anim.loop
            )
        return self._animations['idle']


# Particle system for visual effects
@dataclass
class Particle:
    """Single particle for visual effects."""
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    size: float
    life: float
    max_life: float
    gravity: float = 0.0
    
    def update(self, dt: float) -> bool:
        """
        Update particle.
        
        Returns:
            True if particle is still alive
        """
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravity * dt
        self.life -= dt
        
        return self.life > 0
        
    @property
    def alpha(self) -> int:
        """Get current alpha based on life."""
        return int(255 * (self.life / self.max_life))
        
    @property
    def current_size(self) -> int:
        """Get current size based on life."""
        return max(1, int(self.size * (self.life / self.max_life)))


class ParticleSystem:
    """Manages particle effects."""
    
    def __init__(self, max_particles: int = 1000):
        """Initialize particle system."""
        self.particles: List[Particle] = []
        self.max_particles = max_particles
        
    def emit_dig_particles(self, x: float, y: float, count: int = 5) -> None:
        """Emit particles for digging effect."""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            particle = Particle(
                x=x + random.uniform(-5, 5),
                y=y + random.uniform(-5, 5),
                vx=random.uniform(-30, 30),
                vy=random.uniform(-50, -10),
                color=random.choice([
                    (139, 90, 43),   # Dirt
                    (160, 110, 60),  # Light dirt
                    (100, 65, 30),   # Dark dirt
                ]),
                size=random.uniform(2, 4),
                life=random.uniform(0.3, 0.6),
                max_life=0.6,
                gravity=100.0
            )
            self.particles.append(particle)
            
    def emit_food_particles(self, x: float, y: float, count: int = 3) -> None:
        """Emit particles for food pickup."""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            particle = Particle(
                x=x + random.uniform(-3, 3),
                y=y + random.uniform(-3, 3),
                vx=random.uniform(-20, 20),
                vy=random.uniform(-30, -5),
                color=(255, 200, 100),
                size=random.uniform(1, 3),
                life=random.uniform(0.2, 0.4),
                max_life=0.4,
                gravity=50.0
            )
            self.particles.append(particle)
            
    def emit_water_particles(self, x: float, y: float, count: int = 3) -> None:
        """Emit particles for water pickup."""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            particle = Particle(
                x=x + random.uniform(-3, 3),
                y=y + random.uniform(-3, 3),
                vx=random.uniform(-15, 15),
                vy=random.uniform(-20, -5),
                color=(100, 180, 255),
                size=random.uniform(1, 2),
                life=random.uniform(0.2, 0.4),
                max_life=0.4,
                gravity=30.0
            )
            self.particles.append(particle)
            
    def emit_attack_particles(self, x: float, y: float, count: int = 8) -> None:
        """Emit particles for attack effect."""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(20, 50)
            particle = Particle(
                x=x,
                y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                color=random.choice([
                    (255, 100, 100),
                    (255, 150, 50),
                    (255, 200, 100),
                ]),
                size=random.uniform(2, 4),
                life=random.uniform(0.2, 0.4),
                max_life=0.4,
                gravity=0.0
            )
            self.particles.append(particle)
            
    def emit_death_particles(self, x: float, y: float, 
                            color: Tuple[int, int, int], count: int = 15) -> None:
        """Emit particles for death effect."""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(10, 40)
            particle = Particle(
                x=x,
                y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                color=color,
                size=random.uniform(2, 5),
                life=random.uniform(0.5, 1.0),
                max_life=1.0,
                gravity=20.0
            )
            self.particles.append(particle)
            
    def emit_enemy_spawn_particles(self, x: float, y: float, count: int = 10) -> None:
        """Emit particles for enemy spawn effect."""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(30, 60)
            particle = Particle(
                x=x,
                y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                color=random.choice([
                    (100, 100, 100),
                    (80, 80, 80),
                    (60, 60, 60),
                ]),
                size=random.uniform(2, 4),
                life=random.uniform(0.3, 0.6),
                max_life=0.6,
                gravity=0.0
            )
            self.particles.append(particle)
            
    def update(self, dt: float) -> None:
        """Update all particles."""
        self.particles = [p for p in self.particles if p.update(dt)]
        
    def draw(self, screen: pygame.Surface, camera_offset: Tuple[int, int]) -> None:
        """Draw all particles."""
        for particle in self.particles:
            screen_x = int(particle.x - camera_offset[0])
            screen_y = int(particle.y - camera_offset[1])
            
            # Create surface with alpha
            surf = pygame.Surface((particle.current_size * 2, particle.current_size * 2), 
                                 pygame.SRCALPHA)
            color_with_alpha = (*particle.color, particle.alpha)
            pygame.draw.circle(surf, color_with_alpha, 
                             (particle.current_size, particle.current_size), 
                             particle.current_size)
            screen.blit(surf, (screen_x - particle.current_size, 
                              screen_y - particle.current_size))
                              
    def clear(self) -> None:
        """Clear all particles."""
        self.particles.clear()


# Pheromone visualization
@dataclass
class PheromoneVisual:
    """Visual representation of a pheromone."""
    x: int
    y: int
    pheromone_type: str
    strength: float
    color: Tuple[int, int, int]
    
    @property
    def alpha(self) -> int:
        """Get alpha based on strength."""
        return int(min(150, strength * 150))


class PheromoneRenderer:
    """Renders pheromone trails with visual effects."""
    
    COLORS = {
        'food': (255, 100, 100),
        'home': (100, 255, 100),
        'fear': (255, 50, 50),
        'interaction': (100, 100, 255),
    }
    
    # Maximum alpha for pheromone visualization (prevents bright spots)
    MAX_ALPHA = 80
    
    def __init__(self, tile_size: int = 16):
        """Initialize pheromone renderer."""
        self.tile_size = tile_size
        self._surface_cache: Dict[str, pygame.Surface] = {}
        
    def get_pheromone_surface(self, pheromone_type: str, strength: float,
                              size: int) -> pygame.Surface:
        """Get a surface for rendering a pheromone."""
        # Clamp strength to prevent excessive brightness
        clamped_strength = min(1.0, max(0.0, strength))
        cache_key = f"{pheromone_type}_{clamped_strength:.2f}_{size}"
        
        if cache_key not in self._surface_cache:
            color = self.COLORS.get(pheromone_type, (200, 200, 200))
            # Limit alpha to prevent bright white spots
            alpha = int(min(self.MAX_ALPHA, clamped_strength * self.MAX_ALPHA))
            
            surf = pygame.Surface((size, size), pygame.SRCALPHA)
            
            # Draw a small centered dot instead of gradient circle
            # This prevents the "expanding white spot" effect
            center = size // 2
            # Use a smaller radius for the pheromone visualization
            radius = max(1, size // 4)
            
            # Draw a simple solid circle with limited alpha
            pygame.draw.circle(surf, (*color, alpha), (center, center), radius)
                
            self._surface_cache[cache_key] = surf
            
            # Limit cache size
            if len(self._surface_cache) > 1000:
                # Remove oldest entries
                keys = list(self._surface_cache.keys())[:500]
                for k in keys:
                    del self._surface_cache[k]
                    
        return self._surface_cache[cache_key]
        
    def clear_cache(self) -> None:
        """Clear the surface cache."""
        self._surface_cache.clear()
