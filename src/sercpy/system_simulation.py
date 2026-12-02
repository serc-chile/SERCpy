# -*- coding: utf-8 -*-
"""
Created on Tue Oct 27 15:44:20 2026

@author: Adrian Riebel Brummer
"""

import pandas as pd
from .operating_conditions import OperatingConditions
from .devices import SystemInlet, Device
from .solar import SolarField
from .storage import StorageTank
from .heat_exchanger import HeatExchanger
from .pump import Pump
from .boiler import AutomaticBoiler as Boiler
from .controller import SolarController, LoadTempController, TankChargeController, ExcessTempShutDown
from .fluids import Fluid
import warnings
from timeit import default_timer

class SimulationResult:
    """
    Class that stores the results of a solar thermal system simulation.
    
    Instances of this class are returned by the method Simulation.run of
    the class sercpy.system_simulation.Simulation.
    
    The parameter `time_step_recording_function`, which is used to initialize a
    Simulation instance, should be a function that receives an instance of
    SimulationResult as parameter and call the method SimulationResult.record_results.
    
    Attributes
    ----------
    simulation_time : float
        Time taken by the simulation to run (in seconds).
    
    df : `pd.DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`
        DataFrame containing all the data recorded in every simulation time step.
        The columns' names are the same as the keyword arguments specified by the
        user when calling the method SimulationResult.record_results.
    
    solar_fraction : float
        Number in the range 0 - 1 that expresses the fraction of the total energy
        demand that is provided by the solar installation.
    
    solar_contribution : float
        Total solar energy delivered to the thermal load during the year (J).
    
    security_shutdown_time : float
        Time during which the operation of the solar thermal field was shut down
        because the storage tank reached its maximum allowed temperature (s).
    
    
    
    
    
    """
    def __init__(self):
        self._results_dict = {  }
    
    @property
    def simulation_time(self):
        if not hasattr( self, "_simulation_time" ):
            raise AttributeError("SimulationResult: Attribute 'simulation_time' has not been recorded yet.")
        return self._simulation_time
    
    @property
    def solar_fraction(self):
        """
        Number in the range 0 - 1 that expresses the fraction of the total energy
        demand that is provided by the solar installation.
        """
        if not hasattr(self, "_solar_fraction"):
            return None
        return self._solar_fraction
    
    @solar_fraction.setter
    def solar_fraction(self, value):
        try:
            value = float(value)
        except:
            raise TypeError("SimulationResult: Attribute 'solar_fraction' must be a convertible to type 'float'.")
        if not ( value >= 0 and value <= 1 ):
            raise ValueError("SimulationResult: Attribute 'solar_fraction' must be a numeric value in the range: 0 <= solar_fraction <= 1.")
        self._solar_fraction = value
    
    @property
    def solar_contribution(self):
        "Total solar energy delivered to the thermal load during the year (J)."
        if not hasattr(self, "_solar_contribution"):
            return None
        return self._solar_contribution
    
    @solar_contribution.setter
    def solar_contribution(self, value):
        try:
            value = float(value)
        except:
            raise TypeError("SimulationResult: Attribute 'solar_contribution' must be a convertible to type 'float'.")
        if not value >= 0:
            raise ValueError("SimulationResult: Attribute 'solar_contribution' must be >= 0.")
        self._solar_contribution = value
    
    @property
    def security_shutdown_time(self):
        """
        Time during which the operation of the solar thermal field was shut down
        because the storage tank reached its maximum allowed temperature (s).
        """
        if not hasattr(self, "_security_shutdown_time"):
            return None
        return self._security_shutdown_time
    
    @security_shutdown_time.setter
    def security_shutdown_time(self, value):
        try:
            value = float(value)
        except:
            raise TypeError("SimulationResult: Attribute 'security_shutdown_time' must be a convertible to type 'float'.")
        if not value >= 0:
            raise ValueError("SimulationResult: Attribute 'security_shutdown_time' must be >= 0.")
        self._security_shutdown_time = value
    
    @property
    def df(self):
        """
        DataFrame containing all the data recorded in every simulation time step.
        The columns' names are the same as the keyword arguments specified by the
        user when calling the method SimulationResult.record_results.
        """
        return pd.DataFrame.from_dict( self._results_dict )
    
    def start_simulation(self):
        """
        Method that records the time instant when the simulation started in order
        to compute the simulation time afterwards.
        
        Returns
        -------
        None.
        
        """
        self._simulation_start_time = default_timer()
        
    def finish_simulation(self):
        """
        Method that computes the simulation time (attribute `simulation_time`).

        Raises
        ------
        AttributeError
            If the instant when the simulation started has not been computed yet.

        Returns
        -------
        None.

        """
        if not hasattr( self, "_simulation_start_time" ):
            raise AttributeError("SimulationResult: Simulation time could not be recorded because the starting time was not recorded.")
        
        self._simulation_time = default_timer() - self._simulation_start_time
        delattr( self, "_simulation_start_time" )
    
    def __getattr__(self, name):
        
        if not name in self._results_dict:
            raise AttributeError(f"'SimulationResult' object has no attribute '{name}'")
        return self._results_dict[ name ]
        
    def record_results( self, **kwargs ):
        for key in kwargs:
            if key in self._results_dict:
                self._results_dict[ key ].append( kwargs[ key ] )
            else:
                self._results_dict[ key ] = [ kwargs[ key ] ]

class Simulation:
    """
    Class to simulate a thermal system operating during a whole year.
    
    Parameters
    ----------
    operating_conditions : :doc:`OperatingConditions </operating_conditions/operating_conditions>`
        Object that provides the operating conditions of the system (weather and thermal demand).
    
    devices_list : list of :ref:`Device <device_class>` or inherited classes
        List of components of the thermal system. The components should be ready to be used
        in a simulation; this implies:
            
            - The connections between them must already be established.
            - The convergence criteria of all components must be set.
    
    time_step_recording_function : func
        Function that takes an instance of SimulationResult, carries out the
        necessary calculations based on the results delivered by the components of the
        thermal system, and records those results in the SimulationResults instance
        by calling the method SimulationResult.record_result.
        
    Attributes
    ----------
    operating_conditions : :doc:`OperatingConditions </operating_conditions/operating_conditions>`
        Same as the argument provided at initialization.
    
    devices_list : list of :ref:`Device <device_class>` or inherited classes
        Same as the argument provided at initialization.
    
    time_step_recording_function : func
        Same as the argument provided at initialization.
    
    """
    
    def __init__( self, operating_conditions, devices_list, time_step_recording_function, max_iterations ):
        
        self.operating_conditions = operating_conditions
        self.devices_list = devices_list
        self.time_step_recording_function = time_step_recording_function
        self._max_iterations = max_iterations
        
    @property
    def operating_conditions(self):
        if not hasattr( self, "_operating_conditions" ):
            raise AttributeError( "Simulation: Attribute 'operating_conditions' has not been specified." )
        return self._operating_conditions
    
    @operating_conditions.setter
    def operating_conditions(self, value):
        if not isinstance( value, OperatingConditions ):
            raise TypeError("Simulation: Attribute 'operating_conditions' must be an instance of sercpy.operating_conditions.OperatingConditions.")
        self._operating_conditions = value
    
    @property
    def devices_list(self):
        if not hasattr( self, "_devices_list" ):
            raise AttributeError("Simulation: Attribute 'devices_list' has not been specified.")
        return self._devices_list
    
    @devices_list.setter
    def devices_list(self, value):
        if not ( type( value ) is list and all( [ isinstance( element, Device ) for element in value  ] ) ):
            raise TypeError("Simulation: Attribute 'devices_list' must be a list of instances of sercpy.devices.Device")
        self._devices_list = value
        
    @property
    def time_step_recording_function(self):
        if not hasattr( self, "_time_step_recording_function" ):
            raise AttributeError("Simulation: Attribute 'time_step_recording_function' has not been specified.")
        return self._time_step_recording_function
    
    @time_step_recording_function.setter
    def time_step_recording_function(self, value):
        if not callable( value ):
            raise TypeError("Simulation: Attribute 'time_step_recording_function' must be a callable element.")
        self._time_step_recording_function = value
    
    def compute_time_step( self , time_step_number, simulation_result ):
        
        conditions = self._operating_conditions.get_conditions( time_step_number )
        
        it = 0
        while True:
            
            for device in self._devices_list:
                
                device.compute_outputs( conditions, it )
                
            it = it + 1
            
            if all([ device.convergence for device in self._devices_list ] ):
                break
            
            if it == self._max_iterations:
                break
            
        for device in self._devices_list:
            device.update_state()
        
        if time_step_number >= 0:
            simulation_result.record_results( timestamp = conditions[ 'timestamp' ] )
            self.record_time_step( simulation_result )
                
    def run( self, pre_heating_days = 0 ):
        
        simulation_result = SimulationResult()
        
        for attribute_name in [
                
                "max_iterations",
                "devices_list", ]:
            
            if not hasattr( self, "_" + attribute_name ):
                class_name = self.__class__.__name__
                raise AttributeError( f"{ class_name }: Attribute '{attribute_name}' has not been defined." )
        
        pre_heating_time_steps = self._operating_conditions.time_steps_per_day*pre_heating_days
        
        simulation_result.start_simulation()
        
        for time_step_number in range( - pre_heating_time_steps, self._operating_conditions.time_steps_per_year ):
            self.compute_time_step( time_step_number, simulation_result )
            
        simulation_result.finish_simulation()
            
        return simulation_result
    
    def record_time_step( self, simulation_result ):
        
        self._time_step_recording_function( simulation_result )

class HeatingSystem1( Simulation ):
    """
    Simulation of a thermal system where a solar installation operates in series
    with an auxiliary (conventional) heater.
    
    The solar installation consists of a solar field coupled to a stratified
    storage tank.
    
    The system has two heat exchangers: one through which the storage tank
    receives energy from the solar field, and another one through which the thermal
    load gets heated with energy from the storage tank.
    
    After getting pre-heated in the second heat exchanger just mentioned, the
    flow that represents the thermal load of the system passes through a
    conventional heater, where it receives the remaining energy needed to reach
    the setpoint temperature.
    
    When the storage tank that belongs to the solar stage of the system is capable
    of delivering more energy than that needed to reach the setpoint temperature of the
    load flow, a controller automatically reduces the flowrate that is taken from the
    storage tank to heat that flow, so that the setpoint is not surpassed.
    
    This system also has a "security shutdown controller". This controller
    shuts down the solar field (actually, the pump that propels the heat transfer
    fluid through the solar field) when a certain maximum temperature has been
    reached inside the tank 
    
    Parameters
    ----------
    solar_field : :doc:`SolarField </devices/solar/solar_field_class>`
        Solar field of the thermal system
    
    operating_conditions : :doc:`OperatingConditions </operating_conditions/operating_conditions>`
        Object that contains the conditions under which the system operates during a
        typical year. The information stored in this object encompasses both
        meteorological- and thermal demand conditions.
    
    storage_tank : :doc:`StorageTank </devices/storage/storagetank_class>`, optional
        Energy storage tank. If not provided, a tank is defined internally based
        on the size of the solar field.
    
    conventional_heater : :doc:`AutomaticBoiler </devices/boiler/automatic_boiler_class>`, optional
        Conventional boiler currently used as heat source, which is used as auxiliary
        heater in the simulation. This object **must** be provided to the 
        simulation, but it does not necessarily have to be provided through
        this parameter. An indirect way of providing it is through the parameter
        `operating_conditions`. In order for this to work,
        a conventional heater must have been provided when initializing the
        `DemandProfile` instance that was then used to
        create the `OperatingConditions` instance (parameter `heater`
        of `DemandProfile`).
    
    HX1 : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`, optional
        Heat exchanger through wich the storage tank gets charged with thermal energy
        from the storage tank. If not provided, 
    
    HX2 : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`, optional
        complete here...
    
    min_irradiance : float, optional
        complete here...
    
    solar_field_pump : :doc:`Pump </devices/pump/pump>`, optional
        complete here...
    
    tank_charge_pump : :doc:`Pump </devices/pump/pump>`, optional
        complete here...
    
    tank_discharge_pump : :doc:`Pump </devices/pump/pump>`, optional
        complete here...
    
    tank_max_temp : float, optional
        complete here...
    
    shutdown_hysteresis_dT : float, optional
        complete here...
    
    tank_charge_controller : bool, optional
        complete here...
    
    tank_charge_min_dT : float, optional
        complete here...
    
    solar_field_fluid : :doc:`Fluid </fluids/fluid_class>`, optional
        complete here...
    
    tank_discharge_turnon_dT : float, optional
        complete here...
    
    tank_discharge_turnoff_dT : float, optional
        complete here...
    
    relative_tolerance : float, optional
        complete here...
    
    max_iterations : int, optional
        complete here...
    
    
    """
    
    def __init__(
            
            self, *,
            
            solar_field,
            operating_conditions,
            storage_tank = None,
            conventional_heater = None,
            HX1 = None,
            HX2 = None,
            min_irradiance = None,
            solar_field_pump = None,
            tank_charge_pump = None,
            tank_discharge_pump = None,
            tank_max_temp = None,
            shutdown_hysteresis_dT = None,
            tank_charge_controller = None,
            tank_charge_min_dT = None,
            solar_field_fluid = None,
            tank_discharge_turnon_dT = None,
            tank_discharge_turnoff_dT = None,
            relative_tolerance = None,
            max_iterations = None, ):
        
        # Check that solar_field, operating_conditions, and conventional_heater have been correctly provided.
        
        if not isinstance(solar_field, SolarField):
            raise TypeError("HeatingSystem1: Argument 'solar_field' must be an instance of sercpy.solar.SolarField'.")
        
        if not isinstance( operating_conditions, OperatingConditions ):
            raise TypeError("HeatingSystem1: Argument 'solar_field' must be an instance of sercpy.operating_conditions.OperatingConditions'.")
            
        if conventional_heater is not None:
            if not isinstance( conventional_heater, Boiler ):
                raise TypeError("HeatingSystem1: Argument 'conventional_heater' must be an instance of sercpy.boiler.AutomaticBoiler.")
                
            if operating_conditions.heater is not None and conventional_heater is not operating_conditions.heater:
                warnings.warn( "HeatingSystem1: Conventional heater provided as initialization argument is different from the one used to construct the demand profile. The one provided as argument for HeatingSystem1 will be used for the simulation." )
        
        elif operating_conditions.heater is not None:
            conventional_heater = operating_conditions.heater
            
        else:
            raise TypeError("HeatingSystem1: Argument 'operating_conditions' (class: OperatingConditions) does not have a conventional heater stored as attribute. Hence, the heater must be provided as argument to HeatingSystem1.")
        
        # Copy the heater to simulate the solar system and the control system  (boiler only) in parallel
        
        auxiliary_heater = conventional_heater.copy()
        
        # Compute features of the storage tank if it was not provided by the user
        if storage_tank is None:
            
            if tank_max_temp is None:
                tank_max_temp = max( [ 100, operating_conditions.max_Tin + 30, operating_conditions.max_Tset + 20 ] )
            
            else:
                try:
                    tank_max_temp = float( tank_max_temp )
                except:
                    raise TypeError("HeatingSystem1: Argument 'tank_max_temp' must be a numeric value.")
                if not ( tank_max_temp >= 30 and tank_max_temp <= 250 ):
                    raise ValueError("HeatingSystem1: Argument 'tank_max_temp' must be in the range 30°C <= tank_max_temp <= 250°C.")
                if tank_max_temp <= operating_conditions.max_Tin:
                    raise ValueError(f"HeatingSystem1: Maximum allowed temperature of the tank (argument 'tank_max_temp', value {tank_max_temp} is lower than (or equal to) the system's inlet temperature: {operating_conditions.max_Tin})")
            
            tank_fluid_T_ref = ( tank_max_temp + operating_conditions.min_Tin ) / 2
            
            if tank_max_temp <= 120:
                tank_fluid = Fluid( 'water', p = 400000, T_ref = tank_fluid_T_ref  )
                tank_volume = 0.12 * solar_field.collection_area
            else:
                tank_fluid = Fluid( 'therminol 66', T_ref = tank_fluid_T_ref )
                tank_volume = 0.26 * solar_field.collection_area
            
            
            tank_aspect_ratio = 1.5
            storage_tank = StorageTank(
                
                volume = tank_volume,
                aspect_ratio = tank_aspect_ratio,
                stored_fluid = tank_fluid )
            
        else:
            if not isinstance(storage_tank, StorageTank):
                raise TypeError("HeatingSystem1: Argument 'storage_tank' must be an instance of sercpy.storage.StorageTank.")
            
            if storage_tank.stored_fluid.can_boil:
                tank_max_allowed_temp = storage_tank.stored_fluid.T_sat - 5
            else:
                tank_max_allowed_temp = storage_tank.stored_fluid.T_max - 2
            
            if tank_max_temp is None:
                tank_max_temp = max( [ 100, operating_conditions.max_Tin + 30, operating_conditions.max_Tset + 20 ] )
                if tank_max_temp > tank_max_allowed_temp:
                    tank_max_temp = max( [ operating_conditions.max_Tin + 20, operating_conditions.max_Tset + 10 ] )
                if tank_max_temp > tank_max_allowed_temp:
                    if 'Glycol' in storage_tank.stored_fluid.fluid_name:
                        raise ValueError("HeatingSystem1: Models for water-glycol mixtures are limited to 120°C. The system's operating temperature is too high for this fluid to be used as energy-storing fluid inside the tank. Consider switching to a thermal oil as energy storing fluid.")
                    raise ValueError("HeatingSystem1: The boiling temperature of the fluid stored inside the tank is too low for the system's operating temperature. Consider switching to a thermal oil as energy storing fluid, or rising the pressure of the water inside the tank.")
            else:

                try:
                    tank_max_temp = float( tank_max_temp )
                except:
                    raise TypeError("HeatingSystem1: Argument 'tank_max_temp' must be a numeric value.")
                if not ( tank_max_temp >= 30 and tank_max_temp <= 250 ):
                    raise ValueError("HeatingSystem1: Argument 'tank_max_temp' must be in the range 30°C <= tank_max_temp <= 250°C.")
                if tank_max_temp <= operating_conditions.max_Tin:
                    raise ValueError(f"HeatingSystem1: Maximum allowed temperature of the tank (argument 'tank_max_temp', value {tank_max_temp} is lower than (or equal to) the system's inlet temperature: {operating_conditions.max_Tin})")
                if tank_max_temp > tank_max_allowed_temp:
                    if 'Glycol' in storage_tank.stored_fluid.fluid_name:
                        raise ValueError(f"HeatingSystem1: Models for water-glycol mixtures are limited to 120°C. The maximum temperature set for the tank ({tank_max_temp}°C) is too close to this limit or higher than it. Consider switching to a thermal oil, or pressurized water, as energy storing fluid.")
                    raise ValueError(f"HeatingSystem1: The boiling temperature of the fluid stored inside the tank is too low for the maximum temperature set for the tank ({tank_max_temp}°C). Consider switching to a thermal oil as energy storing fluid, or rising the pressure of the water inside the tank.")
        
        # Define inlet positions of the storage tank
        if not storage_tank.io_positions_defined:
            storage_tank.io_relative_heights = [ ( 1, 0 ), ( 0, 1 ) ]
        
        # Define solar field's heat transfer fluid
        if solar_field_fluid is None:
            
            if tank_max_temp > 105:
                solar_field_fluid_T_ref = ( tank_max_temp + operating_conditions.min_Tin ) / 2 + 10
                solar_field_fluid = Fluid( 'therminol 66', T_ref = solar_field_fluid_T_ref )
            else:
                solar_field_fluid = Fluid("Ethylene Glycol 30%", T_ref = ( tank_max_temp + operating_conditions.min_Tin ) / 2 + 10 )
        else:
            if not isinstance( solar_field_fluid, Fluid ):
                raise ValueError("HeatingSystem1: Argument 'solar_field_fluid' must be an instance of sercpy.fluids.Fluid.")
                
        ## Compute default (recommended) rated flowrates for the three pumps of the system
        ## Compute reference reference cp values
        if hasattr( solar_field_fluid, "cp_ref" ):
            solar_field_fluid_cp_ref = solar_field_fluid.cp_ref
        else:
            solar_field_fluid_cp_ref = solar_field_fluid.state( T = ( tank_max_temp + operating_conditions.min_Tin ) / 2 + 10 ).cp
        
        # TO DO: Generalize for solar fields whose collectors have been tested with fluids different from water
        solar_field_default_flowrate = solar_field.rated_flowrate * 4184 / solar_field_fluid_cp_ref
        
        tank_fluid_cp_ref = storage_tank.stored_fluid.cp_ref
        
        if hasattr( operating_conditions.fluid, "cp_ref" ):
            load_fluid_cp_ref = operating_conditions.fluid.cp_ref
        else:
            load_fluid_cp_ref = operating_conditions.fluid.state( T = ( operating_conditions.max_Tset + operating_conditions.min_Tin ) / 2 ).cp
        
        # Defult flowrates
        solar_field_default_flowrate = solar_field.rated_flowrate * 4184 / solar_field_fluid_cp_ref
        tank_charge_default_flowrate = solar_field_default_flowrate * solar_field_fluid_cp_ref / tank_fluid_cp_ref
        tank_discharge_default_flowrate = operating_conditions.max_flowrate * load_fluid_cp_ref / tank_fluid_cp_ref
            
        # Define Pump instances if they have not been provided by the user
        if solar_field_pump is None:
            solar_field_pump = Pump( solar_field_default_flowrate )
        
        if not isinstance( solar_field_pump, Pump ):
            raise TypeError("HeatingSystem1: Argument 'solar_field_pump' must be an instance of sercpy.pump.Pump.")
        
        if tank_charge_pump is None:
            tank_charge_pump = Pump( tank_charge_default_flowrate )
        
        if not isinstance( tank_charge_pump, Pump ):
            raise TypeError("HeatingSystem1: Argument 'tank_charge_pump' must be an instance of sercpy.pump.Pump.")
        
        if tank_discharge_pump is None:
            tank_discharge_pump = Pump( tank_discharge_default_flowrate )
        
        if not isinstance( tank_discharge_pump, Pump ):
            raise TypeError("HeatingSystem1: Argument 'tank_discharge_pump' must be an instance of sercpy.pump.Pump.")
            
        # Compute default flowrates of the heat exchangers
        HX1_default_rated_flowrate = max( [  solar_field_pump.rated_flowrate * solar_field_fluid_cp_ref / 4184,  tank_charge_pump.rated_flowrate * tank_fluid_cp_ref / 4184 ] )
        HX2_default_rated_flowrate = max( [  tank_discharge_pump.rated_flowrate * tank_fluid_cp_ref / 4184,  operating_conditions.max_flowrate * load_fluid_cp_ref / 4184 ] )
        
        if HX1 is None:
            HX1 = HeatExchanger(
                rated_effectiveness = 0.85,
                rated_water_flowrate = HX1_default_rated_flowrate )
        
        if not isinstance(HX1, HeatExchanger):
            raise TypeError("HeatingSystem1: Argument 'HX1' must be an instance of sercpy.heat_exchanger.HeatExchanger.")
        
        if HX2 is None:
            HX2 = HeatExchanger(
                rated_effectiveness = 0.85,
                rated_water_flowrate = HX2_default_rated_flowrate )
        
        if not isinstance(HX2, HeatExchanger):
            raise TypeError("HeatingSystem1: Argument 'HX2' must be an instance of sercpy.heat_exchanger.HeatExchanger.")
        
        system_inlet_solar = SystemInlet()
        system_inlet_control = SystemInlet()
        
        solar_field.set_connections( inlet = solar_field_pump.outlet )
        solar_field_pump.set_connections( inlet = HX1.outlet_source )
        HX1.set_connections( inlet_source = solar_field.outlet, inlet_load = tank_charge_pump.outlet )
        tank_charge_pump.set_connections( inlet = storage_tank.outlet_1 )
        storage_tank.set_connections( inlet_1 = HX1.outlet_load, inlet_2 = HX2.outlet_source )
        tank_discharge_pump.set_connections( inlet = storage_tank.outlet_2 )
        HX2.set_connections( inlet_source = tank_discharge_pump.outlet, inlet_load = system_inlet_solar.outlet )
        auxiliary_heater.set_connections( inlet = HX2.outlet_load )
        conventional_heater.set_connections( inlet = system_inlet_control.outlet )
        
        solar_field.outlet.flowrate = 0
        solar_field.outlet.state = solar_field_fluid.state( T = 40 )
        
        if shutdown_hysteresis_dT is None:
            shutdown_hysteresis_dT = 5
        else:
            try:
                shutdown_hysteresis_dT = float( shutdown_hysteresis_dT )
            except:
                raise TypeError("HeatingSystem1: Argument 'shutdown_hysteresis_dT' must be convertible to type 'float'.")
            if not shutdown_hysteresis_dT > 0:
                raise ValueError("HeatingSystem1: Argument 'shutdown_hysteresis_dT' must be larger than zero.")
        
        security_shutdown_controller = ExcessTempShutDown(
            
            tank = storage_tank,
            tank_max_temp = tank_max_temp,
            hysteresis = shutdown_hysteresis_dT )
        
        if min_irradiance is None:
            min_irradiance = 150
        else:
            try:
                min_irradiance = float( min_irradiance )
            except:
                raise TypeError("HeatingSystem1: Argument 'min_irradiance' must be convertible to type 'float'.")
            if not min_irradiance > 0:
                raise ValueError("HeatingSystem1: Argument 'min_irradiance' must be larger than zero.")

        solar_controller = SolarController(
            
            min_irradiance = min_irradiance,
            controlled_pump = solar_field_pump,
            security_shutdown = security_shutdown_controller )
        
        if tank_charge_controller is None:
            tank_charge_controller = False
        else:
            if type( tank_charge_controller ) is not bool:
                raise TypeError("HeatingSystem1: Argument 'tank_charge_controller' must be a boolean value.")
        
        if tank_charge_controller:
            if tank_charge_min_dT is None:
                tank_charge_min_dT = 5
            
            try:
                tank_charge_min_dT = float( tank_charge_min_dT )
            except:
                raise TypeError("HeatingSystem1: Argument 'tank_charge_min_dT' must be convertible to type 'float'.")
            if not tank_charge_min_dT > 0:
                raise ValueError("HeatingSystem1: Argument 'tank_charge_min_dT' must be larger than zero.")
            
            tank_to_SF_controller = TankChargeController(
                
                controlled_pump = tank_charge_pump,
                heat_exchanger = HX1,
                min_dT = tank_charge_min_dT,
                temp_tolerance = tank_charge_min_dT*0.1,
                heat_source_controller = solar_controller,
                last_signal_weight = 0,
                iteration_cycle = [ 0, 0, 1, 0 ] )
            
            tank_to_load_controller_iteration_cycle = [ 1, 0, 0, 0, ]
            
        else:
            tank_charge_pump.set_connections( controller = solar_controller )
            tank_to_load_controller_iteration_cycle = [ 1, 0, ]
        
        if tank_discharge_turnon_dT is None:
            turnon_dT_auto = True
            tank_discharge_turnon_dT = operating_conditions.min_dT / 3
        else:
            turnon_dT_auto = False
            try:
                tank_discharge_turnon_dT = float( tank_discharge_turnon_dT )
            except:
                raise TypeError("HeatingSystem1: Argument 'tank_discharge_turnon_dT' must be convertible to type 'float'.")
            if not tank_discharge_turnon_dT > 0:
                raise ValueError("HeatingSystem1: Argument 'tank_discharge_turnon_dT' must be larger than zero.")
        
        if tank_discharge_turnoff_dT is None:
            tank_discharge_turnoff_dT = tank_discharge_turnon_dT / 3
        else:
            if turnon_dT_auto:
                raise TypeError("HeatingSystem1: Argument 'tank_discharge_turnoff_dT' cannot be set manually if 'tank_discharge_turnon_dT' is not set manually as well.")
            try:
                tank_discharge_turnoff_dT = float( tank_discharge_turnoff_dT )
            except:
                raise TypeError("HeatingSystem1: Argument 'tank_discharge_turnoff_dT' must be convertible to type 'float'.")
            if not tank_discharge_turnoff_dT > 0:
                raise ValueError("HeatingSystem1: Argument 'tank_discharge_turnoff_dT' must be larger than zero.")
        
        tank_to_load_controller = LoadTempController(
            
            controlled_pump = tank_discharge_pump,
            heat_exchanger = HX2,
            tank = storage_tank,
            turn_on_dT = tank_discharge_turnon_dT,
            turn_off_dT = tank_discharge_turnoff_dT,
            temp_tolerance = operating_conditions.min_dT*0.02,
            last_signal_weight = 0,
            iteration_cycle = tank_to_load_controller_iteration_cycle )
        
        devices_list = [
            
            system_inlet_solar,
            security_shutdown_controller,
            solar_controller,
            solar_field,
            solar_field_pump,
            HX1,
            tank_charge_pump,
            storage_tank,
            tank_discharge_pump,
            HX2,
            auxiliary_heater,
            system_inlet_control, 
            conventional_heater ]
        
        if tank_charge_controller:
            
            devices_list = devices_list + [
                
                tank_to_SF_controller,
                tank_to_load_controller ]
        
        else:
            devices_list = devices_list + [ tank_to_load_controller ]
        
        if relative_tolerance is None:
            relative_tolerance = 1e-3
        else:
            try:
                relative_tolerance = float( relative_tolerance )
            except:
                raise TypeError(f"HeatingSystem1: Argument 'relative_tolerance' must a numeric value, not {type(relative_tolerance)}.")
            if not ( relative_tolerance >= 1e-8 and relative_tolerance <= 5e-2 ):
                raise ValueError("HeatingSystem1: Argument 'relative_tolerance' must be in the range: 1e-8 <= relative_tolerance <= 5e-2.")
        
        for device in devices_list:
            
            device.set_convergence_criteria(
                
                relative_tolerance = relative_tolerance,
                temp_normalization_range = operating_conditions.min_dT )
        
        if max_iterations is None:
            max_iterations = 200
        else:
            try:
                assert max_iterations.is_integer()
            except:
                raise TypeError("HeatingSystem1: Argument 'max_iterations' must be an integer value.")
            max_iterations = int( max_iterations )
            if not ( max_iterations >= 10 and max_iterations <= 500 ):
                raise ValueError("HeatingSystem1: Argument 'max_iterations' must be in the range 10 <= max_iterations <= 500.")
        
        def time_step_recording_function( simulation_result ): 
            
            simulation_result.record_results(
                
                solar_field_power = HX1.useful_power,
                useful_solar_power = HX2.useful_power,
                conventional_power_solar = auxiliary_heater.useful_power,
                conventional_power_control = conventional_heater.useful_power,
                conventional_consumption_solar = auxiliary_heater.consumption_rate,
                conventional_consumption_control = conventional_heater.consumption_rate,
                emission_rate_solar = auxiliary_heater.emission_rate,
                emission_rate_control = conventional_heater.emission_rate,
                security_shutdown = 1*( security_shutdown_controller.control_signal == 0 ),
                convergence = all( [ device.convergence for device in devices_list ] ),  )
        
        super().__init__( operating_conditions, devices_list, time_step_recording_function, max_iterations )
        
    @property
    def solar_field(self):
        return self.devices_list[ 3 ]
    
    @property
    def storage_tank(self):
        return self.devices_list[ 7 ]
    
    @property
    def conventional_heater(self):
        return self.devices_list[ 12 ]
    
    @property
    def HX1(self):
        return self.devices_list[ 5 ]
    
    @property
    def HX2(self):
        return self.devices_list[ 9 ]
    
    def run( self, pre_heating_days = 10 ):
        
        if not type(  pre_heating_days ) is int:
            raise TypeError("HeatingSystem1.run: Argument 'pre_heating_days' must be an int.")
        if not pre_heating_days >= 0:
            raise ValueError("HeatingSystem1.run: Argument 'pre_heating_days' must be >= 0.")
        
        simulation_result = super().run( pre_heating_days )
        simulation_result.solar_fraction = sum( simulation_result.useful_solar_power ) / sum( simulation_result.conventional_power_control )
        time_step = ( simulation_result.timestamp[ 1 ]  - simulation_result.timestamp[ 0 ] ).total_seconds()
        simulation_result.solar_contribution = time_step*sum( simulation_result.useful_solar_power )
        simulation_result.security_shutdown_time = time_step * sum( simulation_result.security_shutdown )
        
        return simulation_result
    