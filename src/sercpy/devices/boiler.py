# -*- coding: utf-8 -*-
"""
Created on Thu Nov 19 10:38:19 2026

@author: Adrian Riebel Brummer
"""

from .base import Outlet, Device
from ..units import convert_units, get_unit_types
import warnings
import numpy as np

# For fuels, emission factor (EF) is expressed in kg_CO2 / kg_fuel
# For electricity, it is expressed in kg_CO2 / J. WARNING: This value may vary largely
# depending on the technology used by each country to produce electricity
_fuel_database = {
    
    'LPG': {'name': 'Liquefied petroleum gas', 'density': 2.15, 'density_liquid': 537, 'LHV': 45.5e6, 'HHV': 49.3e6, 'EF': 2.98463 }, # liquified petroleum gas
    'NG': {'name': 'Natural gas', 'density': 0.777, 'LHV': 47.1e6, 'HHV': 52.2e6, 'EF': 2.6928 }, # natural gas
    'CH4': {'name': 'Methane', 'density': 0.716, 'LHV': 50.0e6, 'HHV': 55.5e6, 'EF': 2.75 }, # methane
    'C3H8': {'name': 'Propane', 'density': 1.875, 'density_liquid': 498, 'LHV': 46.4e6, 'HHV': 50.4e6, 'EF': 3 }, # propane
    'C4H10': {'name': 'Butane', 'density': 2.51, 'density_liquid': 578, 'LHV': 45.3e6, 'HHV': 49.1e6, 'EF': 3.035 }, # butane
    'DIESEL': {'name': 'Diesel', 'density': 846, 'LHV': 42.6e6, 'HHV': 45.6e6, 'EF': 3.1863 }, # diesel
    'COAL': {'name': 'Coal', 'density': 1300, 'LHV': 29.0e6, 'HHV': 30.2e6, 'EF': 2.44068 }, # bituminous coal
    'BIOMASS': {'name': 'Biomass', 'density': 760*0.9, 'LHV': 14.4e6, 'HHV': 17.6e6, 'EF': 1.7472 }, # biomass
    'FUELOIL5': { 'name':  'Fuel Oil No. 5', 'density': 952, 'LHV': 40.8e6, 'HHV': 43.4e6, 'EF': 3.14 }, # Fuel oil No 5
    'FUELOIL6': { 'name':  'Fuel Oil No. 6', 'density': 985, 'LHV': 40.2e6, 'HHV': 42.5e6, 'EF': 3.14 }  } # Fuel oil No 6

_fuel_alias_dict = {
    
    'LIQUEFIEDPETROLEUMGAS': 'LPG',
    'LIQUIDPETROLEUMGAS': 'LPG',
    'LIQUEFIEDPETROLGAS': 'LPG',
    'LIQUIDPETROLGAS': 'LPG',
    'LIQUEFIEDOILGAS': 'LPG',
    'LIQUIDOILGAS': 'LPG',
    'PETROLEUMGAS': 'LPG',
    'PETROLGAS': 'LPG',
    'OILGAS': 'LPG',
    'LPGAS': 'LPG',
    'GLP': 'LPG',
    'NATURALGAS': 'NG',
    'GN': 'NG',
    'METHANE': 'CH4',
    'PROPANE': 'C3H8',
    'BUTANE': 'C4H10',
    'FUELOILN5': 'FUELOIL5',
    'FUELOILNO5': 'FUELOIL5',
    'FO5': 'FUELOIL5',
    'FON5': 'FUELOIL5',
    'FONO5': 'FUELOIL5',
    'FUELOILN6': 'FUELOIL6',
    'FUELOILNO6': 'FUELOIL6',
    'FO6': 'FUELOIL6',
    'FON6': 'FUELOIL6',
    'FONO6': 'FUELOIL6' }

class AutomaticBoiler( Device ):
    """
    Model for a boiler that automatically adjusts 
    its power to heat a flow to
    a desired setpoint temperature.
    
    It has a constant thermal efficiency.
    
    Several widely used fuels (and electricity)
    are supported as heat sources.
    If the boiler to be modeled uses a fuel
    that is not supported, the user can
    introduce the fuel's features manually
    through the initialization parameters of the class.
    
    Supported heat sources are:
        
        - Electricity
        - Liquefied petroleum gas (alias: LPG)
        - Natural gas (alias: NG)
        - Methane (alias: CH4)
        - Propane (alias: C3H8)
        - Butane (alias: C4H10)
        - Diesel
        - Fuel Oil No. 5 (alias: Fuel oil 5)
        - Fuel Oil No. 6 (alias: Fuel oil 6)
        - Coal
        - Biomass
        
    The user must also keep in mind that, in the case of electricity, no default
    emission factor is available. Therefore, if the parameter `emission_factor`
    is left unspecified for boilers that use electricty, emissions will not be
    computed.
    
    Parameters
    ----------
    efficiency : float
        Thermal efficiency of the boiler. Its value must be >= 0.01 (i.e. 1%).
        It can be larger than `1` if it is defined using the fuel's lower heating
        value (LHV) as reference (see the argument `heating_value_type`).
    
    heat_source : str
        One of the supported heat sources listed above. If not provided
        (or if the string provided does not correspond to one of the supported heat sources),
        the fuel's features can be specified with the parameters below.

    heating_value_type : str, optional
        String defining whether the higher- or the lower heating value of
        the supported fuel introduced through the argument `heat_source` is used
        to define the efficiency of the bolier (argument `efficiency`).
        For the higher heating value, accepted strings are `"H"`, `"high"`,
        `"higher"`, and `"HHV"`. For the lower heating value,
        accepted strings are `"L"`, `"low"`, `"lower"`, `"LHV"`. If not provided,
        this parameter defaults to `"LHV"`.
    
    fuel_heating_value : float
        Heating value of the boiler's fuel. If `heat_source` is not
        specified, this parameter is mandatory. If a supported fuel is introduced
        through `heat_source` and `fuel_heating_value` is also provided, the value
        specified in `fuel_heating_value` overrides the one used
        by default.
    
    heating_value_units : str
        Units in which `fuel_heating_value` is being
        specified. See :doc:`Units </units/units>`.
        The units introduced can have the form 'energy/mass' or 'energy/volume'.
        The latter option is only possible if the fuel's density is known, either by
        introducing it through `fuel_density` or by introducing a supported fuel
        through the argument `heat_source`. If not specified, this parameter
        defaults to `"J/kg"`
    
    fuel_density : float
        Density of the boiler's fuel.
        This parameter is never mandatory.
        However, if no supported fuel is introduced
        through `heat_source` and this parameter
        is not specified either, density will be unknown.
        The effect of this is that
        the fuel's heating value cannot
        be introduced in terms of 'energy / volume',
        and the fuel's emission factor cannot
        be introduced in terms of 'CO2 mass / fuel volume'.
        If a supported fuel is introduced
        through `heat_source` and `fuel_density`
        is also provided, the value
        specified in `fuel_density` overrides the one used
        by default.
    
    density_units : str
        Units in which `fuel_heating_value` is being
        specified. See :doc:`Units </units/units>`.
    
    fuel_pressure : float or str
        Manometric (i.e. relative) pressure at which
        the fuel's volumetric consumption is measured.
        It is used to compute the fuel's density so that consumption in terms
        of volume can be converted to consumption in terms of mass.
        This parameter only makes a difference for the following gasoues fuels:
        LPG, NG, Methane, Propane, Butane. If `fuel_density` is provided by the user,
        this parameter is ignored. This parameter can also have the string value `"l"`,
        which means that volumetric consumption is measured for liquefied gas
        (i.e., the density of liquefied gas is considered). This only applies to
        LPG, Propane, and Butane. An alternative to this parameter is `fuel_pressure_abs`.
        If none of these two parameters is provided, it is assumed that volumetric consumption
        is measured at atmospheric pressure. This is true for many consumption meters, which
        automatically convert the volume measured to the volume the gas would have at
        standard temperature and pressure conditions.
    
    fuel_pressure_abs : float
        Same effect as `fuel_pressure`. The difference is that this parameter is
        interpreted aas the absolute gas pressure (not relative). Only one of
        the two parameters can be specified.
    
    pressure_units : str
        Units in which `fuel_pressure` or `fuel_pressure_abs` is being specified.
        See :doc:`Units </units/units>`. If not provided, this parameter defaults
        to `"Pa"`.
    
    emission_factor : float
        Value that defines the ratio between the
        emissions produced by the boiler's
        operation and its consumption.
        For boilers that use electricity, this parameter
        **must** be provided in order for the boiler to compute its
        emissions. There is no default value for the emission factor
        associated to electric energy because
        this value is highly dependent on the
        technology used by energy producers.
        For the other supported heat sources (fuels) there are default
        emission factors. That value can be
        overriden by specifying this parameter.
    
    emission_factor_units : str
        Units in which `emission_factor` is being specified.
        For boilers that use electricity, the units must have the form
        "CO2-equivalent mass per electric energy unit", e.g. `"kg/kWh"`, `"tonne/MWh"`.
        For fuels, it can be defined in three different
        ways: **(1)** CO2-equivalent mass per fuel mass (e.g. `"kg/kg"`);
        **(2)** CO2-equivalent mass per fuel volume (e.g. `"tonne/m3"`); and
        **(3)** CO2-equivalent mass per fuel-equivalent energy (e.g. `"lb/MWh"`).
        In the latter case, the equivalence
        between fuel and energy is computed with the
        heating value of the boiler's fuel.
    
    Attributes
    ----------
    outlet : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing the main fluid outlet of the boiler.
    
    inlet : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing an outlet of another device from which the
        `AutomaticBoiler` instance takes its inputs. It must be set with the
        method `AutomaticBoiler.set_connections`.
    
    efficiency : float
        Thermal efficiency of the boiler. Equal to the value introduced by the
        user at initialization with the same argument name.
    
    heat_source : str
        Name of the energy source of the boiler. This value can be
        one of the supported heat sources listed above, or a different name
        introduced by the user.
    
    fuel_heating_value : float
        Heating value of the fuel (J/kg). If the boiler uses electricity, this
        attribute is `None`.
    
    fuel_density : float
        Density value of the fuel (kg/m3). If the boiler uses electricity, this
        attribute is `None`.
    
    emission_factor : float
        Emission factor of the boiler. If no default value is available and
        no value was provided by the user at initialization, this attribute is
        `None`. See `emission_factor_units` for details on how this value
        must be interpreted.
    
    emission_factor_units : str
        Units in which the emission factor of the boiler is exressed. For
        boilers that use electricity, this attribute is equal to `"kg/J"`,
        i.e. CO2-equivalent mass per energy unit consumed. For other energy
        sources (i.e. fuels), this attribute is equal to `"kg/kg"`,
        i.e. CO2-equivalent mass per fuel mass unit.
    
    consumption_rate_units : str
        Units in which `consumption_rate` (see below) is expressed.
        For boilers that use electricity, this attribute is equal to `"W"`
        (electric power consumption). For other energy sources (i.e. fuels),
        this attribute is equal to `"kg/s"` (fuel mass consumption per time
        unit).
    
    Attributes updated by compute_outputs
    -------------------------------------
    useful_power : float
        Power delivered to the thermal load (W).
    
    emission_rate : float
        Emissions produced by the operation of the boiler (kg/s).
        It is expressed as CO2-equivalent mass per time unit.
    
    consumption_rate : float
        Consumption of the boiler. See the attribute `consumption_rate_units`
        above for more details on how this result must be interpreted.
    
    Methods
    -------
    compute_outputs
        Method to compute the outputs of the `AutomaticBoiler` instance.
        Besides the flow conditions in the boiler's :ref:`outlet <class_outlet>`,
        the attributes listed in the section **"Attributes updated by
        compute_outputs"** are updated by this method.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_connections
        Establish the devices to which the boiler is connected.
        Only keyword argument expected: `inlet`.
        See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria of the
        `AutomaticBoiler` instance in the context of a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    Examples
    --------
    The simplest way to initialize a boiler is using one of the
    fuels that are listed above and an efficiency value.
    
    .. code-block:: python
        
        from sercpy.devices import AutomaticBoiler as Boiler
        
        boiler = Boiler( 
            
            efficiency = 0.8,
            heat_source = 'LPG' )
        
    To initialize an electric boiler, the emission factor must be specified by
    the user; otherwise, emissions will not be computed.
    
    .. code-block:: python
        
        from sercpy.devices import AutomaticBoiler as Boiler
        
        boiler = Boiler( 
            
            efficiency = 0.8,
            heat_source = 'Electricity',
            emission_factor = 0.3,
            emission_factor_units = 'kg/kWh' )
        
        # The emission factor can then be retrieved with the attribute 'emission_factor'
        # The value is expressed in SI units: "kg/J"
        
        print( f"Emissions factor: {boiler.emission_factor}" )
        
        # The units in which the emission factor is being returned can be accessed with
        # the attribute 'emission_factor_units'
        
        print( f"Emissions factor units: {boiler.emission_factor_units}" )
        
    Boilers that use one of the supported fuels listed above do not need the
    emission factor to be specified because a default value is available. However,
    that default value can be overriden by the user.
    
    It must also be noticed that, although the user can specify the emission factor
    in terms of CO2-equivalent mass per fuel-equivalent energy unit, it gets stored
    internally in terms of CO2-equivalent mass per fuel mass unit.
    
    .. code-block:: python
        
        from sercpy.devices import AutomaticBoiler as Boiler
        
        # Using the default emission factor of a fuel
        
        boiler = Boiler( 
            
            efficiency = 0.8,
            heat_source = 'NG' )
        
        # An emission factor is now available without specifying it
        print( f"Emissions factor (defualt): {boiler.emission_factor}" )
        
        # The units are now 'kg/kg'
        print( f"Emissions factor units (defualt): {boiler.emission_factor_units}" )
        
        # The default emission factor can be overriden by manually introducing it
        # In the following example, it is being introduced in terms of
        # CO2-equivalent mass per fuel-equivalent energy
        # However, it is still stored internally in terms of kg/kg
        
        boiler = Boiler( 
            
            efficiency = 0.8,
            heat_source = 'NG',
            emission_factor = 0.15,
            emission_factor_units = 'kg/kWh' )
        
        print( f"Emissions factor (custom value): {boiler.emission_factor}" )
        
        # The units are still 'kg/kg'
        print( f"Emissions factor units (custom value): {boiler.emission_factor_units}" )
    
    Other features of the fuel, such as its heating value, can be introduced
    manually by the user, thereby overriding the value used by default.
    
    .. code-block:: python
    
        from sercpy.devices import AutomaticBoiler as Boiler
        
        # Overriding the default heating value of a fuel
    
        boiler = Boiler( 
            
            efficiency = 0.8,
            heat_source = 'NG',
            fuel_heating_value = 9300,
            heating_value_units = 'kcal/m3' )
        
        # The heating value can be obtained thereafter from the attribute 'fuel_heating_value'
        # The value is always expressed in SI units: 'J/kg'
        
        print( f"Custom heating value: {boiler.fuel_heating_value}" )
    
    """
    
    def __init__(self, *,
                 
                 efficiency,
                 heat_source = None,
                 heating_value_type = None,
                 fuel_heating_value = None,
                 heating_value_units = None,
                 fuel_density = None,
                 density_units = None,
                 fuel_pressure = None,
                 fuel_pressure_abs = None,
                 pressure_units = None,
                 emission_factor = None,
                 emission_factor_units = None ):
        
        if efficiency is None:
            raise TypeError( "AutomaticBoiler: Argument 'efficiency' cannot be None." )
        
        self._efficiency = self._validate_argument( "efficiency", efficiency )
        
        heat_source_corrected = self._validate_argument( "heat_source", heat_source )
        
        emission_factor = self._validate_argument("emission_factor", emission_factor)
        emission_factor_units = self._validate_argument("emission_factor_units", emission_factor_units)
        
        # Case 1: The boiler uses electricity
        if heat_source_corrected in [ 'E', 'ELEC', 'ELECTRICITY', 'ELECTRICPOWER',  ]:
            
            if self._efficiency > 1:
                raise ValueError("AutomaticBoiler: Argument 'efficiency' must be <= 1.")
            
            self._heat_source = 'Electricity'
            self._fuel_heating_value = None
            self._fuel_density = None
            
            if emission_factor is not None:
                if emission_factor_units is not None:
                    try:
                        self._emission_factor = convert_units(emission_factor, emission_factor_units, "kg/J")
                    except:
                        raise ValueError( f"AutomaticBoiler: Argument 'emission_factor_units' is not valid (value provided: {emission_factor_units}). For electricity, emission factor must have units with the form 'mass / energy'" )
                else:
                    self._emission_factor = emission_factor
            else:
                self._emission_factor = None
                
            self.outlet = Outlet()
            return
        
        heating_value_type = self._validate_argument("heating_value_type", heating_value_type )
        fuel_heating_value = self._validate_argument("fuel_heating_value", fuel_heating_value )
        heating_value_units = self._validate_argument("heating_value_units", heating_value_units )
        fuel_density = self._validate_argument("fuel_density", fuel_density )
        density_units = self._validate_argument("density_units", density_units )
        fuel_pressure = self._validate_argument("fuel_pressure", fuel_pressure )
        fuel_pressure_abs = self._validate_argument("fuel_pressure_abs", fuel_pressure_abs )
        pressure_units = self._validate_argument("pressure_units", pressure_units )
        
        known_fuel = ( heat_source_corrected in _fuel_database or
                       heat_source_corrected in _fuel_alias_dict   )
        
        # Case 2: The fuel used by the boiler is not registered in the database
        # All features must be obtained from parameters provided by the user.
        if not known_fuel:
            
            if self._efficiency > 1:
                raise ValueError("AutomaticBoiler: Argument 'efficiency' must be <= 1.")
            
            self._heat_source = heat_source
            
            if fuel_heating_value is None:
                raise TypeError("AutomaticBoiler: No valid 'heat_source' was provided. Hence, 'fuel_heating_value' must be provided.")
                
            if fuel_density is None:
                warnings.warn("AutomaticBoiler: Fuel density is unknown. Boiler consumption cannot be processed or obtained in terms of volume or volumetric flowrate.")
                self._fuel_density = None
            else:
                if density_units is not None:
                    try:
                        self._fuel_density = convert_units( fuel_density, density_units, 'kg/m3' )
                    except:
                        raise ValueError( f"AutomaticBoiler: Argument 'density_units' is not valid  (value provided: {density_units}). Density must have units with the form 'mass / volume'")
                else:
                    self._fuel_density = fuel_density
                
            if heating_value_units is not None:
                try:
                    heating_value_unit_types = get_unit_types( heating_value_units )
                except:
                    raise ValueError(f"AutomaticBoiler: Argument 'heating_value_units' is not valid. Units provided: {heating_value_units}.")
                if not heating_value_unit_types in [ 'energy / mass', 'energy / volume' ]:
                    raise ValueError("AutomaticBoiler: Argument 'heating_value_units' must be a string representing units with the form 'energy / mass' or 'energy / volume'")
                if heating_value_unit_types == 'energy / volume' and self._fuel_density is None:
                    raise TypeError("AutomaticBoiler: Argument 'heating_value_units' has the form 'energy / volume'. In order for this format to be allowed, the fuel's density must be provided.")
                self._fuel_heating_value = convert_units( fuel_heating_value, heating_value_units, 'J/kg', density = self._fuel_density )
            else:
                self._fuel_heating_value = fuel_heating_value
            
            if emission_factor is not None:
                if emission_factor_units is not None:
                    try:
                        emission_factor_unit_types = get_unit_types( emission_factor_units )
                    except:
                        raise ValueError(f"AutomaticBoiler: Argument 'emission_factor_units' is not valid. Units provided: {emission_factor_units}.")
                    if not emission_factor_unit_types in [ 'mass / mass', 'mass / volume', 'mass / energy' ]:
                        raise ValueError("AutomaticBoiler: Argument 'emission_factor_units' must be a string representing units with one of the allowed forms: 'mass / mass', 'mass / volume', or 'mass / energy'")
                    if emission_factor_unit_types == 'mass / volume' and self._fuel_density is None:
                        raise TypeError("AutomaticBoiler: Argument 'emission_factor_units' has the form 'mass / volume'. In order for this format to be allowed, the fuel's density must be provided.")
                    if emission_factor_unit_types == 'mass / energy':
                        emission_factor_mass_per_energy_SI_units = convert_units( emission_factor, emission_factor_units, 'kg/J' )
                        emission_factor_kg_per_kg = emission_factor_mass_per_energy_SI_units * self._fuel_heating_value
                    else:
                        emission_factor_kg_per_kg = convert_units( emission_factor, emission_factor_units, 'kg/kg', density = self._density )
                    self._emission_factor = emission_factor_kg_per_kg
                else:
                    self._emission_factor = emission_factor
            else:
                self._emission_factor = None
                
            self.outlet = Outlet()
            return
        
        # Case 3: The fuel is registered in the database
        # Fuel's features will be set to default values unless they are overriden by the user
        try:
            heat_source_data = _fuel_database[ heat_source_corrected ]
        except KeyError:
            heat_source_data = _fuel_database[ _fuel_alias_dict[ heat_source_corrected ] ]
            
        self._heat_source = heat_source_data[ 'name' ]
        
        if fuel_heating_value is None:
            if heating_value_type is None or heating_value_type == 'LHV':
                self._fuel_heating_value = heat_source_data[ 'LHV' ]
                max_efficiency = float( np.round( heat_source_data[ 'HHV' ] / heat_source_data[ 'LHV' ] - 1e-3, 4 ) )
                if self._efficiency > max_efficiency:
                    raise ValueError(f"AutomaticBoiler: Argument 'efficiency' must be <= {max_efficiency}.")
            else:
                if self._efficiency > 1:
                    raise ValueError("AutomaticBoiler: Argument 'efficiency' must be <= 1.")
                self._fuel_heating_value = heat_source_data[ 'HHV' ]
        
        if fuel_density is not None:
            if density_units is not None:
                try:
                    self._fuel_density = convert_units( fuel_density, density_units, 'kg/m3' )
                except:
                    raise ValueError( f"AutomaticBoiler: Argument 'density_units' is not valid  (value provided: {density_units}). Density must have units with the form 'mass / volume'")
            else:
                self._fuel_density = fuel_density
        elif fuel_pressure is not None and self._heat_source in [ 
                
                'Liquefied petroleum gas',
                'Natural gas',
                'Methane',
                'Propane',
                'Butane', ]:
            
            if fuel_pressure_abs is not None:
                raise TypeError("AutomaticBoiler: Only one of the arguments 'fuel_pressure' and 'fuel_pressure_abs' must be provided.")
            if fuel_pressure == 'l':
                if self._heat_source in [ 'Natural gas', 'Methane', ]:
                    raise ValueError("AutomaticBoiler: Liquefied state (defined by fuel_pressure = 'l') is not supported for methane and natural gas.")
                self._fuel_density = heat_source_data[ 'density_liquid' ]
            else:
                if not fuel_pressure >= 0:
                    raise ValueError("AutomaticBoiler: Argument 'fuel_pressure' must be larger than zero.")
                if pressure_units is not None:
                    try:
                        fuel_pressure = convert_units( fuel_pressure, pressure_units, 'Pa' )
                    except:
                        raise ValueError("AutomaticBoiler: Pressure units provided are not valid (argument 'pressure_units').")
                fuel_pressure_abs = fuel_pressure + 101325
                self._fuel_density = heat_source_data[ 'density' ] * fuel_pressure_abs / 101325
            
        elif fuel_pressure_abs is not None and self._heat_source in [ 
                
                'Liquefied petroleum gas',
                'Natural gas',
                'Methane',
                'Propane',
                'Butane', ]:
            
            if fuel_pressure_abs == 'l':
                if self._heat_source in [ 'Natural gas', 'Methane', ]:
                    raise ValueError("AutomaticBoiler: Liquefied state (defined by fuel_pressure_abs = 'l') is not supported for methane and natural gas.")
                self._fuel_density = heat_source_data[ 'density_liquid' ]
            else:
                if pressure_units is not None:
                    try:
                        fuel_pressure_abs = convert_units( fuel_pressure_abs, pressure_units, 'Pa' )
                    except:
                        raise ValueError("AutomaticBoiler: Pressure units provided are not valid (argument 'pressure_units').")
                if not fuel_pressure_abs >= 100000:
                    raise ValueError(f"AutomaticBoiler: Absolute fuel pressure (argument 'fuel_pressure_abs') must be equivalent to more than 1 bar (i.e. 100000 Pa). Value obtained: {fuel_pressure_abs} Pa.")
                self._fuel_density = heat_source_data[ 'density' ] * fuel_pressure_abs / 101325
                
        else:
            self._fuel_density = heat_source_data[ 'density' ]
        
        if fuel_heating_value is not None:
            if self._efficiency > 1:
                raise ValueError("AutomaticBoiler: Argument 'efficiency' must be <= 1.")
            if heating_value_units is not None:
                try:
                    heating_value_unit_types = get_unit_types( heating_value_units )
                except:
                    raise ValueError(f"AutomaticBoiler: Argument 'heating_value_units' is not valid. Units provided: {heating_value_units}.")
                if not heating_value_unit_types in [ 'energy / mass', 'energy / volume' ]:
                    raise ValueError("AutomaticBoiler: Argument 'heating_value_units' must be a string representing units with the form 'energy / mass' or 'energy / volume'")
                self._fuel_heating_value = convert_units( fuel_heating_value, heating_value_units, 'J/kg', density = self._fuel_density )
            else:
                self._fuel_heating_value = fuel_heating_value
        
        if emission_factor is not None:
            if emission_factor_units is not None:
                try:
                    emission_factor_unit_types = get_unit_types( emission_factor_units )
                except:
                    raise ValueError(f"AutomaticBoiler: Argument 'emission_factor_units' is not valid. Units provided: {emission_factor_units}.")
                if not emission_factor_unit_types in [ 'mass / mass', 'mass / volume', 'mass / energy' ]:
                    raise ValueError("AutomaticBoiler: Argument 'emission_factor_units' must be a string representing units with one of the allowed forms: 'mass / mass', 'mass / volume', or 'mass / energy'")
                if emission_factor_unit_types == 'mass / energy':
                    emission_factor_mass_per_energy_SI_units = convert_units( emission_factor, emission_factor_units, 'kg/J' )
                    emission_factor_kg_per_kg = emission_factor_mass_per_energy_SI_units * self._fuel_heating_value
                else:
                    emission_factor_kg_per_kg = convert_units( emission_factor, emission_factor_units, 'kg/kg', density = self._density )
                self._emission_factor = emission_factor_kg_per_kg
            else:
                self._emission_factor = emission_factor
        else:
            self._emission_factor = heat_source_data[ 'EF' ]
            
        self.outlet = Outlet()
    
    @property
    def efficiency(self):
        return self._efficiency
    
    @property
    def heat_source(self):
        return self._heat_source
    
    @property
    def fuel_heating_value(self):
        return self._fuel_heating_value
    
    @property
    def fuel_density(self):
        return self._fuel_density
    
    @property
    def emission_factor(self):
        return self._emission_factor
    
    @property
    def emission_factor_units(self):
        if self._emission_factor is None:
            return None
        if self._heat_source == "Electricity":
            return "kg/J"
        else:
            return "kg/kg"
        
    @property
    def consumption_rate_units(self):
        if self._heat_source == "Electricity":
            return 'W'
        else:
            return 'kg/s'
        
    @property
    def useful_power(self):
        if not hasattr(self, "_useful_power"):
            raise AttributeError("AutomaticBoiler: Attribute 'useful_power' has not been computed. This attribute gets computed for the first time when the method `compute_outputs` is called.")
        return self._useful_power
        
    @property
    def emission_rate(self):
        if not hasattr(self, "_emission_rate"):
            raise AttributeError("AutomaticBoiler: Attribute 'emission_rate' has not been computed. This attribute gets computed for the first time when the method `compute_outputs` is called.")
        return self._emission_rate
    
    @property
    def consumption_rate(self):
        if not hasattr(self, "_consumption_rate"):
            raise AttributeError("AutomaticBoiler: Attribute 'consumption_rate' has not been computed. This attribute gets computed for the first time when the method `compute_outputs` is called.")
        return self._consumption_rate
    
    @staticmethod
    def _validate_argument( argument_name, value ):
        """
        Private method to confirm that a certain argument provided by the user matches the expected type and other restrictions such as range, in the case of numeric values.
        
        In some cases, this method modifies the argument so that it matches the expected format.
        
        Parameters
        ----------
        argument_name : str
            Name to identify the argument.
        value : any
            Argument value.
        
        Raises
        ------
        ValueError
            Any discrepancy between the expected value and the value provided.
        
        Returns
        -------
        value : any
            Processed value. In most cases, the value returned is the same as the input.
        
        """
        
        if type(argument_name) is not str:
            raise TypeError("SolarField._validate_argument: Argument 'argument_name' must be a string.")
        
        if value is None:
            return None
        
        if argument_name == "efficiency":
            try:
                value = float( value )
            except:
                raise TypeError("AutomaticBoiler: Argument 'efficiency' must be convertible to 'float'.")
            if not value >= 0.01:
                raise ValueError("AutomaticBoiler: Argument 'efficiency' must be >= 0.01.")
        
        if argument_name == "heat_source":
            try:
                value = str(value)
            except:
                raise TypeError("AutomaticBoiler: Argument 'heat_source' must be convergible to type 'str'.")
            value = str( value ).upper().translate(str.maketrans( '', '', ' -_.%' ) )
        
        if argument_name == "heating_value_type":
            
            try:
                value = str(value)
            except:
                raise TypeError("AutomaticBoiler: Argument 'heating_value_type' must be convertible to string.")
            value = value.upper()
            if not value in [ 'L', 'LOW', 'LOWER', 'LHV', 'H', 'HIGH', 'HIGHER', 'HHV' ]:
                raise ValueError("AutomaticBoiler: Argument 'heating_value_type' must be one of the values: 'l', 'low', 'lower', 'lhv', 'h', 'high', 'higher', 'hhv'.")
            if value in [ 'L', 'LOW', 'LOWER', 'LHV' ]:
                value = 'LHV'
            else:
                assert value in [ 'H', 'HIGH', 'HIGHER', 'HHV' ]
                value = 'HHV'
            
        if argument_name in [
                
                "fuel_heating_value" ,
                "fuel_density",
                "emission_factor", ]:
            
            try:
                value = float( value )
            except:
                raise TypeError(f"AutomaticBoiler: Argument '{argument_name}' must be convertible to float.")
            if not value > 0:
                raise ValueError(f"AutomaticBoiler: Argument '{argument_name}' must be larger than zero.")
                
        if argument_name in [
                
                "fuel_pressure",
                "fuel_pressure_abs", ]:
            
            if type( value ) is str and value == 'l':
                return value
            
            try:
                value = float( value )
            except:
                raise TypeError(f"AutomaticBoiler: Argument '{argument_name}' must be convertible to float. The string 'l' is also allowed for liquefied gases.")
        
        if argument_name in [
                
                 "heating_value_units",
                 "density_units",
                 "pressure_units",
                 "emission_factor_units",
                
                ]:
            
            try:
                value = str(value)
            except:
                raise TypeError(f"AutomaticBoiler: Argument '{argument_name}' must be convertible to string.")
        
        return value
    
    def copy(self):
        
        if self._efficiency > 1:
            fuel_heating_value = None
            heating_value_type = 'LHV'
        else:
            fuel_heating_value = self._fuel_heating_value
            heating_value_type = None
        
        new_boiler = AutomaticBoiler(
                 efficiency = self._efficiency,
                 heat_source = self._heat_source,
                 heating_value_type = heating_value_type,
                 fuel_heating_value = fuel_heating_value,
                 fuel_density = self._fuel_density,
                 emission_factor = self._emission_factor )
        
        assert all( [
            
            new_boiler.efficiency == self.efficiency,
            new_boiler.heat_source == self.heat_source,
            new_boiler.fuel_heating_value == self.fuel_heating_value,
            new_boiler.fuel_density == self.fuel_density,
            new_boiler.emission_factor == self.emission_factor,
            new_boiler.emission_factor_units == self.emission_factor_units, ] )
        
        return new_boiler
    
    def set_connections(self, *, inlet ):
        super().set_connections( inlet = inlet )
        
    def consumption_to_thermal_energy( self, consumption, consumption_units, thermal_energy_units = None ):
        
        try:
            unit_type_consumption = get_unit_types( consumption_units )
        except:
            raise ValueError(f"AutomaticBoiler.consumption_to_thermal_energy: consumption units could not be identified. Value provided: { consumption_units }")
        
        if thermal_energy_units is not None:
            try:
                unit_type_thermal_energy = get_unit_types( thermal_energy_units )
            except:
                raise ValueError(f"AutomaticBoiler.consumption_to_thermal_energy: thermal energy units could not be identified. Value provided: { thermal_energy_units }")
            if unit_type_thermal_energy != 'energy':
                raise ValueError("AutomaticBoiler.consumption_to_thermal_energy: Argument 'thermal_energy_units' must correspond to energy units.")
                
        if self._heat_source == 'Electricity':
            if unit_type_consumption != 'energy':
                raise ValueError("AutomaticBoiler.consumption_to_thermal_energy: For electric boilers, the argument 'consumption_units' must correspond to energy units.")
            thermal_energy = self._efficiency * convert_units( consumption, consumption_units, 'J'  )
            
        else:
            if self._fuel_density is None and unit_type_consumption == 'volume':
                raise ValueError(f"AutomaticBoiler.consumption_to_thermal_energy: Consumption cannot be processed in terms of volumetric consumption because the fuel's density is not known. Consumption units specified: {consumption_units}")
            if not unit_type_consumption in [ 'mass', 'volume' ]:
                raise ValueError("AutomaticBoiler.consumption_to_thermal_energy: For non-electric boilers, consumption must be specified in terms of mass or volume.")
            thermal_energy = self._efficiency * self._fuel_heating_value * convert_units( consumption, consumption_units, 'kg', density = self._fuel_density  )
        
        if thermal_energy_units is not None:
            thermal_energy = convert_units( thermal_energy, 'J', thermal_energy_units )
        
        if type( thermal_energy ) is np.ndarray:
            thermal_energy = thermal_energy.astype(float).tolist()
        
        return thermal_energy
    
    def compute_outputs(self, operating_conditions, iteration_number ):
        
        if type( operating_conditions ) is not dict:
            raise TypeError("AutomaticBoiler.compute_outputs: Argument 'operating_conditions' must be a dictionary.")
        
        if not 'T_set' in operating_conditions:
            raise KeyError("AutomaticBoiler: 'T_set' (i.e. setpoint temperature) could not be obtained from 'operating_conditions'.")
        
        if not hasattr( self, "inlet" ):
            raise AttributeError( "AutomaticBoiler.compute_outputs: inlet has not been defined. Use the method AutomaticBoiler.set_connections." )
            
        try:
            flowrate = self.inlet.flowrate
            state_in = self.inlet.state
        except AttributeError:
            self._convergence = False
            return
        
        if not ( type( iteration_number ) is int and iteration_number >= 0 ):
            raise TypeError("AutomaticBoiler.compute_outputs: Argument 'iteration_number' must be an 'int'. Its value must be >= 0.")
            
        if iteration_number == 0:
            self.compute_input_convergence( prior = False )
        else:
            self.compute_input_convergence()
            if self._convergence:
                return
        
        state_set = state_in.fluid.state( T = operating_conditions[ 'T_set' ] )
        
        demanded_power = max([  flowrate*( state_set.h - state_in.h ) , 0 ] )
        
        if demanded_power == 0:
            useful_power = 0
            consumption_rate = 0
        else:
            useful_power = demanded_power
            consumption_rate = demanded_power / self._efficiency
            if self._heat_source != 'Electricity':
                consumption_rate = consumption_rate / self._fuel_heating_value
        
        if self._emission_factor is not None:
            emission_rate = self._emission_factor * consumption_rate
        else:
            emission_rate = None
        
        if flowrate > 0:
            state_out = state_in.fluid.state( h = max( [ state_set.h, state_in.h ] ) )
        else:
            state_out = state_in.fluid.state( T = max( [ state_in.fluid.T_min , operating_conditions[ 'Tamb' ] ] ) )
        
        self.outlet.flowrate = flowrate
        self.outlet.state = state_out
        
        self._useful_power = useful_power
        self._emission_rate = emission_rate
        self._consumption_rate = consumption_rate