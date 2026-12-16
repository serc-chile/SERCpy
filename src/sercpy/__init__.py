# -*- coding: utf-8 -*-
"""
Created on Wed Aug 19 13:51:50 2026

@author: Adrian Riebel Brummer
"""

from importlib.metadata import version, PackageNotFoundError


from .solar import SolarField, SolarCollector
from .heat_exchanger import HeatExchanger
from .storage import StorageTank
from .junctions import FlowDiverter, FlowMixer
from .controller import (
    Controller,
    SolarController,
    TankChargeController,
    LoadTempController,
    ExcessTempShutDown )
from .boiler import AutomaticBoiler
from .pump import Pump

from . import devices

devices.SolarField = SolarField
devices.SolarCollector = SolarCollector
devices.HeatExchanger = HeatExchanger
devices.StorageTank = StorageTank
devices.FlowDiverter = FlowDiverter
devices.FlowMixer = FlowMixer
devices.Controller = Controller
devices.SolarController = SolarController
devices.TankChargeController = TankChargeController
devices.LoadTempController = LoadTempController
devices.ExcessTempShutDown = ExcessTempShutDown
devices.AutomaticBoiler = AutomaticBoiler
devices.Pump = Pump

from .meteo_profile import MeteoProfile
from .demand_profile import DemandProfile

from . import operating_conditions

operating_conditions.MeteoProfile = MeteoProfile
operating_conditions.DemandProfile = DemandProfile

try:
    __version__ = version("sercpy")  # the distribution name from pyproject.toml's [project] name
except PackageNotFoundError:  # running from a source tree that isn't installed
    __version__ = "unknown"