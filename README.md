# SERCpy: solar thermal simulation in Python

[![PyPI version](https://img.shields.io/pypi/v/sercpy)](https://pypi.org/project/sercpy/)
[![Python versions](https://img.shields.io/pypi/pyversions/sercpy)](https://pypi.org/project/sercpy/)
[![Documentation status](https://readthedocs.org/projects/sercpy/badge/?version=latest)](https://sercpy.readthedocs.io/en/latest/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/serc-chile/SERCpy/blob/main/LICENSE.txt)

**SERCpy** is a Python library for simulating solar thermal energy systems, developed by the [Solar Energy Research Center (SERC Chile)](https://sercchile.cl/en/). It models a solar heating system over a typical year and calculates how much of the heat demand can be covered by solar energy.

**SERCpy is under active development, so its features and interface may still change.**

**[Read the SERCpy documentation](https://sercpy.readthedocs.io/en/latest/)**

<br>

<p align="center">
  <img src="https://raw.githubusercontent.com/serc-chile/SERCpy/main/docs/source/images/system_1_layout_no_frame.png" alt="Solar heating system with a solar field, storage tank and auxiliary boiler, as simulated by SERCpy" width="600">
  <br>
  <em>Built-in system layout that can be simulated with <strong>SERCpy</strong>.</em>
</p>

## Features

- **Ready-to-use system:** simulate a solar field and storage tank that preheat the flow to a conventional boiler.
- **Component models:** solar fields, storage tanks, heat exchangers, pumps, boilers, controllers, flow diverters and flow mixers.
- **Custom systems:** create your own devices and combine them in a simulation.
- **Weather and demand profiles:** build the yearly operating conditions from meteorological data and monthly heat demand.
- **Weather data for Chile:** download it automatically with an API key from the Ministry of Energy's [Energías Renovables](https://api.minenergia.cl) platform.
- **Heat transfer fluids:** water, water-glycol mixtures and commercial fluids such as Therminol 66, based on [CoolProp](https://coolprop.org/).
- **Results and plots:** solar fraction, power heat maps and monthly energy shares.

## Installation

SERCpy requires Python 3.12 or later.

```console
pip install sercpy
```

## Quick start

This example simulates a system with 50 solar collectors in Santiago, Chile. It uses the weather file `MeteoData_Santiago.csv`, which is included in the [tutorial download](https://github.com/serc-chile/SERCpy/releases/download/simulation_tutorial/SimulationIn3Steps_tutorial.zip). Place it in your working folder before running the code.

```python
from sercpy.solar import SolarCollector
from sercpy.devices import (
    SolarField,
    AutomaticBoiler, )
from sercpy.operating_conditions import (
    MeteoProfile,
    DemandProfile,
    OperatingConditions, )
from sercpy.simulation import HeatingSystem1

# 1. Solar field
collector = SolarCollector(
    area=2,                     # m2
    length=1.8,                 # m
    n0=0.75,                    # nominal efficiency
    a1=3.5,                     # linear thermal loss coefficient, W/m2 K
    a2=0.002,                   # quadratic thermal loss coefficient, W/m2 K2
    IAM=0.05,                   # ASHRAE model for IAM
    test_flowrate_per_m2=0.02,  # kg/s m2
)
solar_field = SolarField(
    collector=collector,
    total_colls=50,
    row_spacing=3,              # m
    coll_disposition="portrait",
)

# 2. Operating conditions: weather and heat demand
meteo_profile = MeteoProfile(
    tmy_file_path="MeteoData_Santiago.csv",
    solar_field=solar_field,
)
demand_profile = DemandProfile(
    fluid="water",
    T_in=40,                    # °C
    T_set=60,                   # °C
    heater=AutomaticBoiler(efficiency=0.8, heat_source="LPG"),
    monthly_heat_demand=[21.7, 24.3, 26.9, 28.7, 32.1, 36.0,
                         41.7, 41.3, 33.9, 28.7, 25.2, 19.5],
    heat_demand_units="MWh",
    meteo_profile=meteo_profile,
)
operating_conditions = OperatingConditions(
    meteo_profile=meteo_profile,
    demand_profile=demand_profile,
    time_step_min=6,
)

# 3. Simulation (a full year can take a few minutes)
simulation = HeatingSystem1(
    operating_conditions=operating_conditions,
    solar_field=solar_field,
)
result = simulation.run()

print(f"Solar fraction: {result.solar_fraction:.3f}")
# Solar fraction: 0.288
```

The [step-by-step tutorial](https://sercpy.readthedocs.io/en/latest/simulation_tutorial/SimulationIn3Steps_tutorial.html) explains each part and shows how to analyze the results.

<br>

<p align="center">
  <img src="https://raw.githubusercontent.com/serc-chile/SERCpy/main/docs/source/images/monthly_energy_distribution.png" alt="Monthly contributions of solar and conventional energy to the heat demand" width="600">
  <br>
  <em>Monthly contributions of solar and conventional energy to the heat demand.</em>
</p>

## Documentation

- [Getting started](https://sercpy.readthedocs.io/en/latest/getting_started/getting_started.html)
- [Weather and demand conditions](https://sercpy.readthedocs.io/en/latest/operating_conditions/system_operating_conditions.html)
- [Devices](https://sercpy.readthedocs.io/en/latest/devices/devices.html)
- [Simulations](https://sercpy.readthedocs.io/en/latest/simulation/simulation_class.html)
- [Fluids](https://sercpy.readthedocs.io/en/latest/fluids/fluids.html)

## Support

To report a problem or suggest an improvement, [open an issue](https://github.com/serc-chile/SERCpy/issues). You can also write to [serc.chile@uc.cl](mailto:serc.chile@uc.cl).

## License

SERCpy is distributed under the [MIT License](https://github.com/serc-chile/SERCpy/blob/main/LICENSE.txt).
