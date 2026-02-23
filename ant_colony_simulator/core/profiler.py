"""
Profiler Module - Performance measurement and optimization tools
"""

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from functools import wraps
import cProfile
import pstats
import io


@dataclass
class PerformanceMetrics:
    """Stores performance metrics for a system."""
    name: str
    total_time: float = 0.0
    call_count: int = 0
    min_time: float = float('inf')
    max_time: float = 0.0
    
    @property
    def average_time(self) -> float:
        if self.call_count == 0:
            return 0.0
        return self.total_time / self.call_count
    
    def record(self, elapsed: float) -> None:
        self.total_time += elapsed
        self.call_count += 1
        self.min_time = min(self.min_time, elapsed)
        self.max_time = max(self.max_time, elapsed)
    
    def reset(self) -> None:
        self.total_time = 0.0
        self.call_count = 0
        self.min_time = float('inf')
        self.max_time = 0.0
    
    def __str__(self) -> str:
        return (f"{self.name}: avg={self.average_time*1000:.2f}ms, "
                f"total={self.total_time*1000:.2f}ms, "
                f"calls={self.call_count}, "
                f"min={self.min_time*1000:.2f}ms, "
                f"max={self.max_time*1000:.2f}ms")


class Profiler:
    """
    Performance profiler for game systems.
    
    Usage:
        profiler = Profiler()
        
        # Manual profiling
        profiler.start("update_ants")
        # ... code to profile ...
        profiler.end("update_ants")
        
        # Decorator profiling
        @profiler.profile("render_frame")
        def render():
            ...
        
        # Get report
        print(profiler.get_report())
    """
    
    _instance: Optional['Profiler'] = None
    
    def __init__(self):
        self.metrics: Dict[str, PerformanceMetrics] = {}
        self._start_times: Dict[str, float] = {}
        self._frame_metrics: Dict[str, float] = {}
        self._enabled = True
        self._frame_count = 0
        self._fps_samples: List[float] = []
        self._last_fps_time = time.perf_counter()
        
    @classmethod
    def get_instance(cls) -> 'Profiler':
        if cls._instance is None:
            cls._instance = Profiler()
        return cls._instance
    
    def enable(self) -> None:
        self._enabled = True
    
    def disable(self) -> None:
        self._enabled = False
    
    def start(self, name: str) -> None:
        if not self._enabled:
            return
        self._start_times[name] = time.perf_counter()
    
    def end(self, name: str) -> float:
        if not self._enabled:
            return 0.0
        
        if name not in self._start_times:
            return 0.0
        
        elapsed = time.perf_counter() - self._start_times[name]
        del self._start_times[name]
        
        if name not in self.metrics:
            self.metrics[name] = PerformanceMetrics(name=name)
        
        self.metrics[name].record(elapsed)
        self._frame_metrics[name] = elapsed
        
        return elapsed
    
    def profile(self, name: str) -> Callable:
        """Decorator for profiling functions."""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                self.start(name)
                result = func(*args, **kwargs)
                self.end(name)
                return result
            return wrapper
        return decorator
    
    def begin_frame(self) -> None:
        """Mark the beginning of a new frame."""
        self._frame_metrics.clear()
        current_time = time.perf_counter()
        
        # Calculate FPS
        if self._last_fps_time > 0:
            frame_time = current_time - self._last_fps_time
            if frame_time > 0:
                fps = 1.0 / frame_time
                self._fps_samples.append(fps)
                if len(self._fps_samples) > 60:
                    self._fps_samples.pop(0)
        
        self._last_fps_time = current_time
        self._frame_count += 1
    
    def get_fps(self) -> float:
        """Get current FPS (averaged over last 60 frames)."""
        if not self._fps_samples:
            return 0.0
        return sum(self._fps_samples) / len(self._fps_samples)
    
    def get_frame_time(self) -> float:
        """Get frame time breakdown."""
        return sum(self._frame_metrics.values())
    
    def get_report(self, sort_by: str = "total") -> str:
        """Get performance report."""
        if not self.metrics:
            return "No profiling data available."
        
        lines = ["=" * 60, "PERFORMANCE REPORT", "=" * 60]
        lines.append(f"FPS: {self.get_fps():.1f}")
        lines.append(f"Frame Time: {self.get_frame_time()*1000:.2f}ms")
        lines.append("-" * 60)
        
        # Sort metrics
        sorted_metrics = list(self.metrics.values())
        if sort_by == "total":
            sorted_metrics.sort(key=lambda m: m.total_time, reverse=True)
        elif sort_by == "average":
            sorted_metrics.sort(key=lambda m: m.average_time, reverse=True)
        elif sort_by == "calls":
            sorted_metrics.sort(key=lambda m: m.call_count, reverse=True)
        
        for metric in sorted_metrics:
            lines.append(str(metric))
        
        lines.append("=" * 60)
        return "\n".join(lines)
    
    def get_metrics_dict(self) -> Dict:
        """Get metrics as dictionary for UI display."""
        return {
            'fps': self.get_fps(),
            'frame_time': self.get_frame_time() * 1000,
            'systems': {
                name: {
                    'avg_ms': m.average_time * 1000,
                    'total_ms': m.total_time * 1000,
                    'calls': m.call_count
                }
                for name, m in self.metrics.items()
            }
        }
    
    def reset(self) -> None:
        """Reset all metrics."""
        for metric in self.metrics.values():
            metric.reset()
        self._frame_metrics.clear()
        self._fps_samples.clear()
        self._frame_count = 0
    
    def detailed_profile(self, func: Callable, *args, **kwargs) -> str:
        """Run detailed cProfile on a function."""
        pr = cProfile.Profile()
        pr.enable()
        result = func(*args, **kwargs)
        pr.disable()
        
        s = io.StringIO()
        ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
        ps.print_stats(30)
        return s.getvalue()


# Global profiler instance
_profiler = Profiler.get_instance()


def get_profiler() -> Profiler:
    """Get the global profiler instance."""
    return _profiler


class PerformanceOptimizer:
    """
    Utilities for performance optimization.
    """
    
    @staticmethod
    def spatial_hash(objects: List, cell_size: int = 10) -> Dict[tuple, List]:
        """
        Create a spatial hash for efficient proximity queries.
        
        Args:
            objects: List of objects with x, y attributes
            cell_size: Size of each hash cell
            
        Returns:
            Dictionary mapping cell coordinates to object lists
        """
        spatial_hash: Dict[tuple, List] = {}
        
        for obj in objects:
            if not hasattr(obj, 'x') or not hasattr(obj, 'y'):
                continue
            
            cell_x = int(obj.x // cell_size)
            cell_y = int(obj.y // cell_size)
            cell = (cell_x, cell_y)
            
            if cell not in spatial_hash:
                spatial_hash[cell] = []
            spatial_hash[cell].append(obj)
        
        return spatial_hash
    
    @staticmethod
    def get_nearby_objects(spatial_hash: Dict[tuple, List], 
                          x: float, y: float, 
                          radius: float, 
                          cell_size: int = 10) -> List:
        """
        Get objects within radius using spatial hash.
        
        Args:
            spatial_hash: Pre-computed spatial hash
            x, y: Center position
            radius: Search radius
            cell_size: Size of hash cells
            
        Returns:
            List of nearby objects
        """
        result = []
        cell_radius = int(radius // cell_size) + 1
        center_cell_x = int(x // cell_size)
        center_cell_y = int(y // cell_size)
        
        for dx in range(-cell_radius, cell_radius + 1):
            for dy in range(-cell_radius, cell_radius + 1):
                cell = (center_cell_x + dx, center_cell_y + dy)
                if cell in spatial_hash:
                    for obj in spatial_hash[cell]:
                        dist = ((obj.x - x) ** 2 + (obj.y - y) ** 2) ** 0.5
                        if dist <= radius:
                            result.append(obj)
        
        return result
    
    @staticmethod
    def batch_by_texture(renderables: List) -> Dict:
        """
        Group renderable objects by texture for batch rendering.
        
        Args:
            renderables: List of objects with texture/sprite attributes
            
        Returns:
            Dictionary mapping texture to object lists
        """
        batches: Dict = {}
        
        for obj in renderables:
            # Get texture key (could be sprite name, color, etc.)
            if hasattr(obj, 'sprite_key'):
                key = obj.sprite_key
            elif hasattr(obj, 'color'):
                key = obj.color
            else:
                key = id(type(obj))
            
            if key not in batches:
                batches[key] = []
            batches[key].append(obj)
        
        return batches
