"""
Ants Module - Ant entities and behavior

Note: Import specific modules directly to avoid circular imports.
This module only exports base classes that don't depend on other modules.
"""

from ants.ant import Ant, AntType, AntState

__all__ = [
    'Ant', 'AntType', 'AntState',
]

# Import other classes lazily to avoid circular imports
def get_worker_ant():
    from ants.worker_ant import WorkerAnt
    return WorkerAnt

def get_soldier_ant():
    from ants.soldier_ant import SoldierAnt
    return SoldierAnt

def get_nurse_ant():
    from ants.nurse_ant import NurseAnt, Egg
    return NurseAnt, Egg

def get_queen_ant():
    from ants.queen_ant import QueenAnt
    return QueenAnt

def get_ant_manager():
    from ants.ant_manager import AntManager
    return AntManager

def get_ant_behavior():
    from ants.ant_behavior import AntBehavior, TaskType
    return AntBehavior, TaskType
