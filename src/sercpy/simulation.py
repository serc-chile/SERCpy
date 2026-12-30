# -*- coding: utf-8 -*-
"""
Created on Tue Oct 27 15:44:20 2026

@author: Adrian Riebel Brummer
"""

import pandas as pd
from .core import _is_integer
from .operating_conditions.operating_conditions_class import OperatingConditions, NonValidMinute
from .devices.base import SystemInlet, Device
from .devices.solar_module import SolarField
from .devices.storage import StorageTank
from .devices.heat_exchanger import HeatExchanger
from .devices.pump import Pump
from .devices.boiler import AutomaticBoiler as Boiler
from .devices.controller import SolarController, LoadTempController, TankChargeController, ExcessTempShutDown
from .fluids import Fluid
import warnings
from timeit import default_timer
import numpy as np

class SimulationResult:
    """
    Class that stores the results of a solar thermal system simulation.
    
    Instances of this class are returned by the method
    :doc:`Simulation.run </simulation/simulation_methods/run>` of
    the class :doc:`sercpy.simulation.Simulation </simulation/simulation_class>`,
    and are meant to store data series (**"profiles"** from now on) that correspond
    to the results recorded in each time step of the simulation carried out.
    
    To define the results that will be recorded during the simulation, the
    user has to:
        
        1. Define a function that retrieves and computes the relevant
           results, and provides these results to the `SimulationResult`
           instance by calling the method :doc:`SimulationResult.record_results
           </simulation/simulationresult_methods/record_results>`.
           This function should accept the `SimulationResult` instance
           as its only parameter.
        
        2. Provide this function to the :doc:`Simulation
           </simulation/simulation_class>` instance at initialization,
           through the parameter `time_step_recording_function`.
           
    The following is a simplified code that illustrates the
    procedure just described:
    
    .. code-block:: python
    
        from sercpy.devices import StorageTank, SolarField
        from sercpy.simulation import Simulation
        
        # Define a StorageTank instance
        storage_tank = StorageTank(
            
            # storage tank parameters
            
            )
        
        # Define a SolarField instance
        solar_field = SolarField(
            
            # solar field parameters
            
            )
        
        # Define the function time_step_recording_function
        def time_step_recording_function( simulation_result_instance ):
            '''
            Function that gathers the relevant results of a simulation time
            step and stores them in a `SimulationResult` instance.
            
            Parameters
            ----------
            simulation_result : SimulationResult
                Instance of sercpy.simulation.SimulationResult.
            
            Returns
            -------
            None.
            
            '''
            
            # Retrieve the relevant results
            solar_field_power = solar_field.useful_power
            tank_losses = storage_tank.Q_loss
            
            # Provide the results to the SimulationResult instance
            simulation_result_instance.record_results(
                
                solar_field_power = solar_field_power,
                tank_losses = tank_losses, )
        
        # Initialize the Simulation instance
        system_simulation = Simulation(
            
            # other parameters of the Simulation instance
            
            time_step_recording_function = time_step_recording_function
            
            )
        
        # Obtain a SimulationResult instance by running the simulation
        simulation_result = system_simulation.run(
            
            # Simulation.run parameters
            
            )
    
    With that code, the `SimulationResult` instance returned by the method
    :doc:`Simulation.run </simulation/simulation_methods/run>`
    will have **profiles** called `solar_field_power` and `tank_losses`,
    since those were the names of the keyword arguments provided to
    :doc:`SimulationResult.record_results
    </simulation/simulationresult_methods/record_results>`. These **profiles**
    can then be accessed as attributes of the `SimulationResult` instance:
    
    .. code-block:: python
        
        solar_field_power_profile = simulation_result.solar_field_power
        tank_losses_profile = simulation_result.tank_losses
    
    Although the names of the **profiles** stored by the `SimulationResult`
    instance can be defined freely by the user
    (except for the two exceptions specified below),
    there are some profiles that should be defined in order for the
    `SimulationResult` instance to be able to compute some of the results
    listed in the **Attributes** section. It is **not mandatory** to define these
    profiles though; the only effect of not doing it is that the results that depend
    on them cannot be computed when the simulation finishes. These
    expected profiles are the following:
        
    .. rst-class:: compact-list
        
        - `solar_field_power`
            Power produced by the solar field (W) (or solar fields).
        - `solar_power_to_load`
            Power coming from the solar installation
            that is delivered to the thermal load (W).
        - `heater_consumption_with_solar`
            Consumption by the conventional heater (electric power or fuel)
            when using a solar thermal system as energy source.
        - `heater_consumption_without_solar`
            Consumption by the conventional heater (electric power or fuel)
            when it is the only thermal energy source.
        - `heater_power_with_solar`
            Thermal power provided by the conventional heater
            when using a solar thermal system as energy source.
        - `heater_power_without_solar`
            Thermal power provided by the conventional heater
            when it is the only thermal energy source.
        - `heater_emissions_with_solar`
            Emissions produced by the conventional heater's operation
            when using a solar thermal system as energy source.
        - `heater_emissions_without_solar`
            Emissions produced by the conventional heater's operation
            when it is the only thermal energy source.
        - `safety_shutdown`
            Values equal to `1` if the solar field's operation was
            shut down to prevent overheating or any other detrimental effect
            (see :doc:`ExcessTempShutDown </devices/controller/excesstempshutdown>`),
            and `0` otherwise.
    
    **Profiles** that are generated **automatically** during the simulation
    (and should therefore **not** be defined by the function
    `time_step_recording_function`) are:
        
    .. rst-class:: compact-list
        
        - `timestamp`
            List of `pandas.Timestamp
            <https://pandas.pydata.org/docs/reference/api/pandas.Timestamp.html>`_
            instances defining the instant in time to which each data sample
            corresponds.
        - `convergence`
            List of boolean values stating whether convergence was achieved
            in each simulation time step. Convergence is achieved when all
            the :doc:`Device </devices/device_class>` instances
            that make up the system reach convergence during a time step.
    
    Attributes
    ----------
    df : `pd.DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_
        DataFrame containing all the profiles recorded during the simulation.
    
    simulation_time : float
        Time taken by the simulation to run (in seconds).
    
    solar_fraction : float
        Number in the range 0 - 1 that
        expresses the fraction of the total thermal
        demand that is provided by the solar installation.
        For this attribute to be available, the `SimulationResult`
        instance must have profiles called
        `heater_power_with_solar` and `heater_power_without_solar`,
        which represent the net solar power delivered to the thermal load,
        and the thermal power produced by the conventional heater when no solar
        energy system is used, respectively.
    
    solar_contribution : float
        Total solar energy delivered to the thermal load during the simulation period (J).
        In order for this attribute to be available, the `SimulationResult`
        instance must have a profile called `solar_power_to_load`,
        which represents the net solar power delivered to the thermal load.
    
    emissions_reduction : float
        Emissions avoided by the use of the solar thermal system
        (CO2-equivalent kg). In order for this attribute to be available,
        the `SimulationResult` instance must have profiles called
        `heater_emissions_with_solar` and `heater_emissions_without_solar`,
        which correspond to the emissions produced by the operation of the
        conventional heater when a solar thermal system
        is used, and when it is not used, respectively.
    
    consumption_reduction : float
        Consumption of conventional energy sources avoided by the use of the
        solar thermal system. For systems with electric heaters,
        it is returned in joules (J) of electric energy; for fuels, it
        is returned in kg of fuel. In order for this attribute to be available,
        the `SimulationResult` instance must have profiles called
        `heater_consumption_with_solar` and `heater_consumption_without_solar`,
        which correspond to the consumption of the
        conventional heater when a solar thermal system
        is used, and when it is not used, respectively.
    
    safety_shutdown_time : float
        Time (in seconds) during which the operation of the solar thermal field was shut down
        for safety reasons (e.g. to avoid overheating of the system).
        In order for this attribute to be available, the `SimulationResult` instance
        must have a profile called `safety_shutdown`, whose values must be `1`
        when the solar thermal system was shut down for safety reasons, and `0`
        otherwise.
    
    convergence_rate : float
        Value in the range 0 - 1 that represents the fraction of the time steps
        in which convergence was achieved. Convergence is reached if all
        the :doc:`Device </devices/device_class>` instances
        that make up the system reach convergence during a time step.
    
    Methods
    -------
    :doc:`record_results </simulation/simulationresult_methods/record_results>`
        Method to add results to the data series (profiles)
        that store the relevant results of each simulation time step.
    
    :doc:`solar_field_power_heat_map </simulation/simulationresult_methods/solar_field_power_heat_map>`
        Generate an image with a heat map
        showing the thermal power produced by the solar field
        throughout the year.
        
    :doc:`power_to_load_heat_map </simulation/simulationresult_methods/power_to_load_heat_map>`
        Generate an image with a heat map
        showing the solar power delivered to the thermal load
        throughout the year.
    
    :doc:`monthly_energy_share </simulation/simulationresult_methods/monthly_energy_share>`
        Generate an image with a bar plot
        showing the monthly thermal energy contributed by the
        solar thermal system and by the conventional heater.
    
    """
    def __init__(self):
        self._results_dict = {  }
    
    @property
    def df(self):
        """
        DataFrame containing the data recorded in every simulation time step.
        The columns' names are the same as the keyword arguments specified by the
        user when calling the method `SimulationResult.record_results`.
        """
        return pd.DataFrame.from_dict( self._results_dict )
    
    @property
    def simulation_time(self):
        "Time taken by the simulation to run (in seconds)"
        if not hasattr( self, "_simulation_time" ):
            raise AttributeError("SimulationResult: Attribute 'simulation_time' has not been recorded yet.")
        return self._simulation_time
    
    @property
    def solar_fraction(self):
        """
        Number in the range 0 - 1 that expresses the fraction of the total energy
        demand that is provided by the solar installation.
        """
        if not hasattr( self, "_solar_fraction" ):
            if not ( hasattr( self, "solar_power_to_load" ) ):
                raise AttributeError("SimulationResult.solar_fraction: A profile called 'heater_power_with_solar' must be recorded while simulating the system in order to compute this result.")
            if not ( hasattr( self, "heater_power_without_solar" ) ):
                raise AttributeError("SimulationResult.solar_fraction: A profile called 'heater_power_without_solar' must be recorded while simulating the system in order to compute this result.")
            conventional_energy_with_solar = sum( self.heater_power_with_solar )
            conventional_energy_without_solar = sum( self.heater_power_without_solar )
            self._solar_fraction = ( conventional_energy_without_solar - conventional_energy_with_solar ) / conventional_energy_without_solar
        return self._solar_fraction
    
    @property
    def solar_contribution(self):
        """
        Total solar energy delivered
        to the thermal load throughout the simulation (J).
        """
        if not hasattr( self, "_solar_contribution" ):
            if not ( hasattr( self, "solar_power_to_load" ) ):
                raise AttributeError("SimulationResult.solar_contribution: A profile called 'solar_power_to_load' must be recorded while simulating the system in order to compute this result.")
            time_step = ( self.timestamp[ 1 ]  - self.timestamp[ 0 ] ).total_seconds()
            self._solar_contribution = time_step*sum( self.solar_power_to_load )
        return self._solar_contribution
    
    @property
    def emissions_reduction( self ):
        """
        Emissions reduced by the use of the solar field throughout the
        period simulated. It is returned in CO2-equivalent kg.
        """
        if not hasattr( self, "_emissions_reduction" ):
            if not hasattr( self, "heater_emissions_with_solar" ):
                raise AttributeError("SimulationResult.emissions_reduction: A profile called 'heater_emissions_with_solar' must be recorded while simulating the system in order to compute this result.")
            if not hasattr( self, "heater_emissions_without_solar" ):
                raise AttributeError("SimulationResult.emissions_reduction: A profile called 'heater_emissions_without_solar' must be recorded while simulating the system in order to compute this result.")
            if None in self.heater_emissions_without_solar or None in self.heater_emissions_with_solar:
                return None
            time_step = ( self.timestamp[ 1 ]  - self.timestamp[ 0 ] ).total_seconds()
            self._emissions_reduction = time_step * sum( [ emission_without_solar - emission_with_solar for emission_without_solar, emission_with_solar in zip( self.heater_emissions_without_solar, self.heater_emissions_with_solar ) ] )
        return self._emissions_reduction
    
    @property
    def consumption_reduction( self ):
        """
        Consumption of conventional energy sources
        reduced by the use of solar energy throughout the
        period simulated. For systems with electric heaters,
        it is returned in joules (J) of electric energy; for fuels, it
        is returned in kg of fuel.
        """
        if not hasattr( self, "_consumption_reduction" ):
            if not hasattr( self, "heater_consumption_with_solar" ):
                raise AttributeError("SimulationResult.consumption_reduction: A profile called 'heater_consumption_with_solar' must be recorded while simulating the system in order to compute this result.")
            if not hasattr( self, "heater_consumption_without_solar" ):
                raise AttributeError("SimulationResult.consumption_reduction: A profile called 'heater_consumption_without_solar' must be recorded while simulating the system in order to compute this result.")
            time_step = ( self.timestamp[ 1 ]  - self.timestamp[ 0 ] ).total_seconds()
            self._consumption_reduction = time_step * sum( [ consumption_without_solar - consumption_with_solar for consumption_without_solar, consumption_with_solar in zip( self.heater_consumption_without_solar, self.heater_consumption_with_solar ) ] )
        return self._consumption_reduction
    
    @property
    def safety_shutdown_time(self):
        """
        Time during which the operation of the solar thermal field was shut down
        because the storage tank reached its maximum allowed temperature (s).
        """
        if not hasattr(self, "_safety_shutdown_time"):
            if not hasattr( self, "safety_shutdown" ):
                raise AttributeError("SimulationResult.safety_shutdown_time: A profile called 'safety_shutdown' must be recorded while simulating the system in order to compute this result.")
            if not all( [ value in [ 0, 1 ] or type( value )is bool for value in self.safety_shutdown ] ):
                raise ValueError("SimulationResult.safety_shutdown_time: Values in the profile 'safety_shutdown' are expected to be either 0 or 1 (or boolean).")
            time_step = ( self.timestamp[ 1 ]  - self.timestamp[ 0 ] ).total_seconds()
            self._safety_shutdown_time = time_step * sum( self.safety_shutdown )
        return self._safety_shutdown_time
    
    @property
    def convergence_rate(self):
        """
        Value in the range 0 - 1 that represents the fraction of the time steps
        in which convergence was achieved. Convergence is reached if all
        the :doc:`Device </devices/device_class>` instances
        that make up the system reach convergence during a time step.
        """
        return sum( self.convergence ) / len( self.convergence )
    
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
        """
        Custom method to return attributes.
        
        What this method does is to check whether the dictionary that stores the 
        simulation results (attribute "_results_dict") has a component with the same
        name as the attribute looked for.
        
        If it does, it returns that component of the dictionary, which is a list of the
        values recorded in every time step of the simulation.

        Parameters
        ----------
        name : str
            Name of the attribute, which should also be a component of the attribute "_results_dict".

        Raises
        ------
        AttributeError
            If self._results_dict does not have the name provided as a component (key).
        
        Returns
        -------
        list
            List of values of the variable asked for, recorded during the simulation.

        """
        if not name in self._results_dict:
            raise AttributeError(f"'SimulationResult' object has no attribute '{name}'")
        return self._results_dict[ name ]
        
    def record_results( self, **kwargs ):
        """
        Method to add results to the data series (profiles)
        that store the relevant results of each simulation time step.
        
        The names of the keyword arguments provided define the names of
        the recorded profiles, which can be retrieved as attributes of the 
        `SimulationResult` instance after the simulation.
        
        See the :doc:`main documentation of the class </simulation/simulation_result>`
        for further clarification and examples on how this method should be used.
        
        Parameters
        ----------
        **kwargs : any
            Values that will be added to the profiles.

        Returns
        -------
        None.

        """
        for key in kwargs:
            
            if key == "convergence":
                raise ValueError("SimulationResults.record_results: 'convergence' is a reserved profile name.")
            elif key == "timestamp":
                raise ValueError("SimulationResults.record_results: 'timestamp' is a reserved profile name.")
            elif key == "_convergence":
                profile_name = "convergence"
            elif key == "_timestamp":
                profile_name = "timestamp"
            else:
                profile_name = key
            
            if profile_name in self._results_dict:
                self._results_dict[ profile_name ].append( kwargs[ key ] )
            else:
                self._results_dict[ profile_name ] = [ kwargs[ key ] ]
                
    def solar_field_power_heat_map( self, filepath ):
        """
        Generate an image (png format) with a heat map
        showing the thermal power produced by the solar field
        throughout the year.
        
        In order for this method to work properly, the `SimulationResult`
        instance must have a profile called `solar_field_power`. Moreover,
        the simulation carried out must encompass an entire year from
        January 1st to December 31st.
        
        Parameters
        ----------
        filepath : str or `pathlib.Path <https://docs.python.org/3/library/pathlib.html#pathlib.Path>`_
            Name or path of the image that will be generated.
        
        Returns
        -------
        None.
        
        """
        
        if not self._year_through:
            raise ValueError("SimulaationResult.solar_field_power_heat_map: This plot can only be produced with simulations run from the beginning to the end of the year.")
        
        if not hasattr( self, "solar_field_power" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'solar_field_power'.")
            
        if not hasattr( self, "timestamp" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'timestamp'.")
        
        from .plot import power_heat_map
        
        title = "Thermal power produced by the solar field"
        
        power_heat_map( pd.DatetimeIndex( self.timestamp ), self.solar_field_power, title, filepath, correct_time_change = False)

    def power_to_load_heat_map( self, filepath ):
        """
        Generate an image (png format) with a heat map
        showing the solar power delivered to the thermal load
        throughout the year.
        
        In order for this method to work properly, the `SimulationResult`
        instance must have a profile called `solar_power_to_load`. Moreover,
        the simulation carried out must encompass an entire year from
        January 1st to December 31st.
        
        Parameters
        ----------
        filepath : str or `pathlib.Path <https://docs.python.org/3/library/pathlib.html#pathlib.Path>`_
            Name or path of the image that will be generated.
        
        Returns
        -------
        None.
        
        """
        
        if not self._year_through:
            raise ValueError("SimulaationResult.power_to_load_heat_map: This plot can only be produced with simulations run from the beginning to the end of the year.")
        
        if not hasattr( self, "solar_power_to_load" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'solar_power_to_load'.")
            
        if not hasattr( self, "timestamp" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'timestamp'.")
        
        from .plot import power_heat_map
        
        title = "Power delivered to the thermal load"
        
        power_heat_map( pd.DatetimeIndex( self.timestamp ), self.solar_power_to_load, title, filepath, correct_time_change = True )
    
    def monthly_energy_share( self, filepath ):
        """
        Generate an image (png format) with a bar plot
        showing the monthly thermal energy contributed by the
        solar thermal system and by the conventional heater.
        
        In order for this method to work properly, the `SimulationResult`
        instance must have profiles called `solar_power_to_load`
        and `heater_power_with_solar`. Moreover,
        the simulation carried out must encompass an entire year from
        January 1st to December 31st.
        
        Parameters
        ----------
        filepath : str or `pathlib.Path <https://docs.python.org/3/library/pathlib.html#pathlib.Path>`_
            Name or path of the image that will be generated.
        
        Returns
        -------
        None.
        
        """
        
        if not self._year_through:
            raise ValueError("SimulaationResult.monthly_energy_share: This plot can only be produced with simulations run from the beginning to the end of the year.")
        
        if not hasattr( self, "solar_power_to_load" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'solar_power_to_load'.")
        
        if not hasattr( self, "heater_power_with_solar" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'heater_power_with_solar'.")
        
        if not hasattr( self, "timestamp" ):
            raise AttributeError("SimulationResult.solar_field_power_heat_map: Object is expected to have an attribute called 'timestamp'.")
        
        from .plot import monthly_energy_share
        
        monthly_energy_share( pd.DatetimeIndex( self.timestamp ), self.solar_power_to_load, self.heater_power_with_solar, filepath )

class Simulation:
    """
    Class to simulate a thermal system operating throughout a whole year,
    or during a certain period of the year.
    
    The most relevant variables needed to initialize an instance of this class are:
        
        - An instance of :doc:`sercpy.operating_conditions.OperatingConditions
          </operating_conditions/operating_conditions>` to provide the yearly profiles
          of the conditions under which the system operates.
        
        - A `list <https://docs.python.org/3/builtins/stdtypes.html#list>`_
          of :doc:`Device </devices/device_class>` instances that model the components
          of the thermal system. The connections between the system's components
          must already be established (see :doc:`Device.set_connections
          </devices/device_methods/set_connections>`).
        
        - A function that defines how to retrieve the relevant results
          of each simulation time step after the iterations have finished,
          and stores these results in a :doc:`SimulationResult
          </simulation/simulation_result>` instance by calling the method
          :doc:`SimulationResult.record_results
          </simulation/simulationresult_methods/record_results>`.
          This parameter may be hard to grasp; therefore, an example is provided
          in the **Examples** section below.
    
    Parameters
    ----------
    operating_conditions : :doc:`OperatingConditions </operating_conditions/operating_conditions>`
        Object that provides the operating conditions of the system (weather and thermal demand).
    
    devices_list : list of :doc:`Device </devices/device_class>`-derived objects
        List of components of the thermal system. The connections between them
        must already be established. See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`.
    
    time_step_recording_function : func
        Function that takes a :doc:`SimulationResult
        </simulation/simulation_result>`
        instance as its only argument, carries out the
        necessary calculations based on the results delivered by the components of the
        thermal system, and records those results in the `SimulationResult` instance
        by calling the method :doc:`SimulationResult.record_results
        </simulation/simulationresult_methods/record_results>`. See the **Examples**
        section for further clarification.
    
    max_iterations : int, optional
        Maximum number of allowed iterations per time step. If not provided,
        it defaults to `100`.
    
    relative_tolerance : float, optional
        Value used to set the convergence criteria of the devices that have not
        been assigned this feature yet. If not provided, it defaults to `1e-3`.
        See the method :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`.
        
    Attributes
    ----------
    operating_conditions : :doc:`OperatingConditions </operating_conditions/operating_conditions>`
        Same as the argument provided at initialization.
    
    devices_list : list of :doc:`Device </devices/device_class>`-derived objects
        Same as the argument provided at initialization.
    
    time_step_recording_function : func
        Same as the argument provided at initialization.
    
    max_iterations : int
        Maximum number of allowed iterations within a single time step.
    
    Methods
    -------
    :doc:`run </simulation/simulation_methods/run>`
        Method to simulate the system in operation.
    
    Examples
    --------
    The code below shows the function used as
    `time_step_recording_function` for the built-in `Simulation`-derived class
    :doc:`HeatingSystem1 </simulation/heatingsystem1>`.
    
    As discussed in the :doc:`documentation of the method
    SimulationResult.record_results
    </simulation/simulationresult_methods/record_results>`,
    the profiles constructed during the simulation can then be accessed as
    attributes of the `SimulationResult`, with the same names as the
    keyword arguments provided to that method.
    
    .. code-block:: python
    
        def time_step_recording_function( simulation_result ):
            '''
            Function that gathers the relevant results of a simulation time
            step and stores them in a `SimulationResult` instance.
            
            Parameters
            ----------
            simulation_result : SimulationResult
                Instance of sercpy.simulation.SimulationResult.
            
            Returns
            -------
            None.
            
            '''
            
            # All variables with the suffix 'with_solar' refer to the case
            # in which a solar thermal system is used along with a conventional heater
            
            # All variables with the suffix 'with_solar' refer to the case
            # in which only a conventional heater is used as energy source
            
            # The term "heater" is used for the conventional heater
            
            simulation_result.record_results(
                
                # Power produced by the solar field
                solar_field_power = HX1.useful_power,
                
                # Power coming from the solar thermal system being delivered
                # to the thermal load
                solar_power_to_load = HX2.useful_power,
                
                # Heater consumption (electricity or fuel)
                heater_consumption_with_solar = auxiliary_heater.consumption_rate,
                heater_consumption_without_solar = conventional_heater.consumption_rate,
                
                # Heater useful power (i.e. thermal power delivered to the flow)
                heater_power_with_solar = auxiliary_heater.useful_power,
                heater_power_without_solar = conventional_heater.useful_power,
                
                # Emissions produced by the conventional heater
                heater_emissions_with_solar = auxiliary_heater.emission_rate,
                heater_emissions_without_solar = conventional_heater.emission_rate,
                
                # Whether the solar thermal system is out of operation to avoid
                # overheating of the system
                safety_shutdown = 1*( safety_shutdown_controller.control_signal == 0 )
                
                )
    
    """
    
    def __init__( self,
                 
                 operating_conditions,
                 devices_list,
                 time_step_recording_function,
                 max_iterations = None,
                 relative_tolerance = None ):
        
        class_name = self.__class__.__name__
        
        if not isinstance(operating_conditions, OperatingConditions):
            raise TypeError("Simulation: Argument 'operating_conditions' must be an instance of sercpy.operating_conditions.OperatingConditions.")
            
        if type( devices_list ) is not list:
            raise TypeError("Simulation: Argument 'devices_list' must be a list.")
        
        if not all( [ isinstance( element, Device ) for element in devices_list ] ):
            raise TypeError("Simulation: All elements of 'devices_list' must be instances of sercpy.devices.Device.")
            
        if not callable( time_step_recording_function ):
            raise TypeError("Simulation: Argument 'time_step_recording_function' must be a callable object.")
        
        if max_iterations is None:
            max_iterations = 100
            
        if not _is_integer( max_iterations ):
            raise TypeError("Simulation: Argument 'max_iterations' must be an integer value.")
        
        if relative_tolerance is None:
            relative_tolerance = 1e-3
        
        try:
            relative_tolerance = float( relative_tolerance )
        except:
            raise TypeError( f"{ class_name }: 'relative_tolerance' must be convertible to type 'float'." )
            
        if not ( relative_tolerance >= 1e-8 and relative_tolerance <= 5e-2 ):
            raise ValueError( f"{ class_name }: Argument 'relative_tolerance' must be in the range 1e-8 <= relative_tolerance <= 5e-2." )
            
        max_iterations = int( max_iterations )
        
        self.operating_conditions = operating_conditions
        self.devices_list = devices_list
        self.time_step_recording_function = time_step_recording_function
        self.max_iterations = max_iterations
        
        for device in self.devices_list:
            
            if not device.convergence_criteria_defined:
                
                device.set_convergence_criteria( relative_tolerance = relative_tolerance, temp_normalization_range = self.operating_conditions.min_dT )
        
    @property
    def operating_conditions(self):
        """
        Instance of sercpy.operating_conditions.OperatingConditions that
        stores the conditions under which
        the thermal system operates during one typical year.
        """
        if not hasattr( self, "_operating_conditions" ):
            raise AttributeError( "Simulation: Attribute 'operating_conditions' has not been specified." )
        return self._operating_conditions
    
    @operating_conditions.setter
    def operating_conditions(self, value):
        """
        Instance of sercpy.operating_conditions.OperatingConditions that
        stores the conditions under which
        the thermal system operates during one typical year.
        """
        if not isinstance( value, OperatingConditions ):
            raise TypeError("Simulation: Attribute 'operating_conditions' must be an instance of sercpy.operating_conditions.OperatingConditions.")
        self._operating_conditions = value
    
    @property
    def devices_list(self):
        """
        List of instances of sercpy.devices.Device that represent the
        components of the thermal system. It is the list
        provided at initialization with the same parameter name.
        """
        if not hasattr( self, "_devices_list" ):
            raise AttributeError("Simulation: Attribute 'devices_list' has not been specified.")
        return self._devices_list
    
    @devices_list.setter
    def devices_list(self, value):
        """
        List of instances of sercpy.devices.Device that represent the
        components of the thermal system. It is the list
        provided at initialization with the same parameter name.
        """
        if not ( type( value ) is list and all( [ isinstance( element, Device ) for element in value  ] ) ):
            raise TypeError("Simulation: Attribute 'devices_list' must be a list of instances of sercpy.devices.Device")
        self._devices_list = value
        
    @property
    def time_step_recording_function(self):
        """
        Callable object that receives
        a `sercpy.simulation.SimulationResult` instance as argument and
        calls the method `SimulationResult.record_results`
        in order to store the results of
        the current time step.
        It is the object provided at initialization with the
        same parameter name.
        """
        if not hasattr( self, "_time_step_recording_function" ):
            raise AttributeError("Simulation: Attribute 'time_step_recording_function' has not been specified.")
        return self._time_step_recording_function
    
    @time_step_recording_function.setter
    def time_step_recording_function(self, value):
        """
        Callable object that receives
        a `sercpy.simulation.SimulationResult` instance as argument and
        calls the method `SimulationResult.record_results`
        in order to store the results of
        the current time step.
        It is the object provided at initialization with the
        same parameter name.
        """
        if not callable( value ):
            raise TypeError("Simulation: Attribute 'time_step_recording_function' must be a callable element.")
        self._time_step_recording_function = value
        
    @property
    def max_iterations(self):
        """
        Maximum number of allowed iterations for each simulation time step.
        It is the value provided at initialization with the
        same parameter name.
        """
        return self._max_iterations
        
    @max_iterations.setter
    def max_iterations(self, value):
        """
        Maximum number of allowed iterations for each simulation time step.
        It is the value provided at initialization with the
        same parameter name.
        """
        if not _is_integer( value ):
            raise TypeError("Simulation: Attribute 'max_iterations' must be an integer value.")
        value = int( value )
        self._max_iterations = value
    
    def _compute_time_step( self , time_step_number, simulation_result, record_results ):
        """
        Method to compute the results for a single time step.
        
        This method calls the method `compute_outputs` of all devices of the
        thermal system, until all of them achieve convergence or the maximum
        number of iterations allowed is reached.

        Parameters
        ----------
        time_step_number : int
            Time step number within the year.
        
        simulation_result : SimulationResult
            Instance of sercpy.simulation.SimulationResult where the results
            will be stored once the iterations are finished. This is only done
            if the parameter `record_results` is `True`.
        
        record_results : bool
            Boolean value stating whether the results of the time step will be
            recorded in the instance of SimulationResult provided through the
            parameter `simulation_result`.

        Returns
        -------
        None.

        """
        
        conditions = self._operating_conditions.get_conditions( time_step_number )
        
        it = 0
        while True:
            
            for device in self._devices_list:
                
                device.compute_outputs( conditions, it )
                
            it = it + 1
            
            if all([ device.convergence for device in self._devices_list ] ):
                convergence = True
                break
            
            if it == self._max_iterations:
                convergence = False
                break
            
        for device in self._devices_list:
            device.update_state()
        
        if record_results:
            
            if time_step_number >= self._operating_conditions.time_steps_per_year:
                timestamp = conditions[ 'timestamp' ].replace( year = conditions[ 'timestamp' ].year + 1 )
            else:
                timestamp = conditions[ 'timestamp' ]
            
            simulation_result.record_results(
                _timestamp = timestamp,
                _convergence = convergence )
            
            self._time_step_recording_function( simulation_result )
    
    def _process_datetime( self, datetime, argument_name ):
        """
        Method that tries to extract the attributes `month`, `day`, `hour`,
        and `minute` of an object, checks whether they meet the conditions
        to be interpreted as a date-time, and returns the four values as
        'int' instances.

        """
        class_name = self.__class__.__name__
        try:
            month = datetime.month
        except:
            try:
                month = datetime[ 'month' ]
            except:
                raise TypeError(f"{class_name}.run: Argument '{argument_name}' is expected to have an attribute called 'month'.")
        if not _is_integer( month ):
            raise TypeError(f"{class_name}.run: Attribute 'month' of argument '{argument_name}' is expected be an integer value.")
        
        try:
            day = datetime.day
        except:
            try:
                day = datetime[ 'day' ]
            except:
                raise TypeError(f"{class_name}.run: Argument '{argument_name}' is expected to have an attribute called 'day'.")
        if not _is_integer( day ):
            raise TypeError(f"{class_name}.run: Attribute 'day' of argument '{argument_name}' is expected be an integer value.")
            
        try:
            hour = datetime.hour
        except:
            try:
                hour = datetime[ 'hour' ]
            except:
                raise TypeError(f"{class_name}.run: Argument '{argument_name}' is expected to have an attribute called 'hour'.")
        if not _is_integer( hour ):
            raise TypeError(f"{class_name}.run: Attribute 'hour' of argument '{argument_name}' is expected be an integer value.")
        
        try:
            minute = datetime.minute
        except:
            try:
                minute = datetime[ 'minute' ]
            except:
                raise TypeError(f"{class_name}.run: Argument '{argument_name}' is expected to have an attribute called 'minute'.")
        if not _is_integer( minute ):
            raise TypeError(f"{class_name}.run: Attribute 'minute' of argument '{argument_name}' is expected be an integer value.")
        
        month, day, hour, minute = int( month ), int( day ), int( hour ), int( minute )
        
        if not ( month >= 1 and month <= 12 ):
            raise ValueError("{class_name}.run: Attribute 'month' of argument '{argument_name}' is not within the allowed range: 1 <= month <= 12.")
        max_day = [ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 ][ month - 1 ]
        if not ( day >= 1 and day <= max_day ):
            raise ValueError(f"{class_name}.run: Attribute 'day' of argument '{argument_name}' is not within the allowed range for the month specified: 1 <= day <= {max_day}.")
        if not ( hour >= 0 and hour <= 23 ):
            raise ValueError("{class_name}.run: Attribute 'hour' of argument '{argument_name}' is not within the allowed range: 0 <= hour <= 23.")
        if not ( minute >= 0 and minute <= 59 ):
            raise ValueError("{class_name}.run: Attribute 'minute' of argument '{argument_name}' is not within the allowed range: 0 <= minute <= 59.")
        
        return month, day, hour, minute
                
    def run( self,
            
            pre_heating_days = None,
            datetime_init = None,
            datetime_end = None,
            include_right = None ):
        """
        Method to simulate the system in operation.
        
        Parameters
        ----------
        pre_heating_days : int, optional
            Number of days previous to the
            actual beginning of the simulation that are simulated in order for
            devices with thermal inertia (e.g. storage tanks) to reach
            an internal state consistent with the operating conditions of the
            system. This period is **not**
            recorded as part of the simulation results.
            If not provided, it defaults to `0`
            (i.e. no overheating period).
        
        datetime_init : `datetime.datetime <https://docs.python.org/3/library/datetime.html#datetime.datetime>`_ or similar, optional
            Object specifying the date and time at which the simulation begins.
            The year is ignored.
            If not provided, it defaults to January 1st at 00:00.
        
        datetime_end : `datetime.datetime <https://docs.python.org/3/library/datetime.html#datetime.datetime>`_ or similar, optional
            Object specifying the date and time at which the simulation ends.
            The year is ignored.
            See also the parameter `include_right`.
            If not provided, it defaults to the end of the year.
        
        include_right : bool, optional
            Whether to compute the time step corresponding to the instant defined
            by `datetime_end`. If this parameter is set to `False`, the time step
            just before that instant is the last one simulated. If not provided,
            it defaults to `True`.
        
        Returns
        -------
        simulation_result : :doc:`SimulationResult </simulation/simulation_result>`
            Instance of `sercpy.Simulation.SimulationResult` that contains the
            results of the simulation, recorded according to the function
            `time_step_recording_function` provided at :doc:`initialization
            </simulation/simulation_class>`.
        
        """
        
        class_name = self.__class__.__name__
        
        if pre_heating_days is None:
            pre_heating_days = 0
        
        if not _is_integer( pre_heating_days ):
            raise TypeError(f"{class_name}.run: Argument 'pre_heating_days' must be an integer value.")
        pre_heating_days = int( pre_heating_days )
        if not pre_heating_days >= 0:
            raise ValueError(f"{class_name}.run: Argument 'pre_heating_days' must be >= 0.")
            
        if include_right is None:
            include_right = True
        if not ( type( include_right ) is bool or include_right in [ 0, 1 ] ):
            raise TypeError(f"{class_name}.run: Argument 'include_right' must a boolean value.")
        
        if not self._operating_conditions.time_step_assigned:
            raise Exception("SERCpy: {class_name} can not be run. A time step length must be assigned to instances of the class 'OperatingConditions' before they are used in a system simulation.")
        
        if datetime_init is None:
            time_step_init = 0
        else:
            month_0, day_0, hour_0, minute_0 = self._process_datetime( datetime_init, "datetime_init" )
            try:
                time_step_init = self.operating_conditions.find_time_step( month_0, day_0, hour_0, minute_0 )
            except NonValidMinute:
                raise ValueError(f"{class_name}.run: Argument 'datetime_init' is not valid because the instance of OperatingConditions only has timestamps with the following minutes: {self.operating_conditions.valid_minutes}.")
            
        if datetime_end is None:
            time_step_end = self._operating_conditions.time_steps_per_year
        else:
            month_f, day_f, hour_f, minute_f = self._process_datetime( datetime_end, "datetime_end" )
            try:
                time_step_end = self.operating_conditions.find_time_step( month_f, day_f, hour_f, minute_f ) + 1
            except NonValidMinute:
                raise ValueError(f"{class_name}.run: Argument 'datetime_end' is not valid because the instance of OperatingConditions only has timestamps with the following minutes: {self.operating_conditions.valid_minutes}.")
        
        if time_step_end <= time_step_init + 1:
            time_step_end = time_step_end + self._operating_conditions.time_steps_per_year
            
        if datetime_end is not None and not include_right:
            time_step_end = time_step_end - 1
        
        simulation_result = SimulationResult()
        
        if time_step_init == 0 and time_step_end == self._operating_conditions.time_steps_per_year:
            simulation_result._year_through = True
        else:
            simulation_result._year_through = False
        
        for attribute_name in [
                
                "max_iterations",
                "devices_list", ]:
            
            if not hasattr( self, "_" + attribute_name ):
                class_name = self.__class__.__name__
                raise AttributeError( f"{ class_name }: Attribute '{attribute_name}' has not been defined." )
        
        pre_heating_time_steps = self._operating_conditions.time_steps_per_day*pre_heating_days
        
        simulation_result.start_simulation()
        
        for time_step_number in range( time_step_init - pre_heating_time_steps, time_step_end ):
            
            self._compute_time_step( time_step_number, simulation_result, time_step_number >= time_step_init )
        
        simulation_result.finish_simulation()
        
        return simulation_result
    
accepted_grid_parameters = {
    
    "tank_volume": "Tank volume [m3]",
    "tank_n_nodes": "Tank nodes",
    "total_colls": "Total collectors",
    "time_step_min": "Time step [min]", }

def result_data( result_name, ref_amount, consumption_units = None ):

    result_names = [
        
        "simulation_time",
        "solar_fraction",
        "solar_contribution" ,
        "emissions_reduction" ,
        "consumption_reduction" ,
        "safety_shutdown_time" ,
        "convergence_rate", ]
    
    assert result_name in result_names
    
    if result_name == "simulation_time":
        return 1, "Simulation time [s]", "Simulation time"
    if result_name == "solar_fraction":
        return 100, "Solar fraction [%]", "Solar fraction"
    if result_name == "solar_contribution":
        factor_kWh = 1/3.6e6
        ref_amount = ref_amount * factor_kWh
        if ref_amount < 5000:
            factor = 1
            units = 'kWh'
        elif ref_amount >= 5000 and ref_amount < 5000000:
            factor = 1e-3
            units = 'MWh'
        else:
            factor = 1e-6
            units = 'GWh'
        return factor_kWh * factor, f"Energy contributed [{units}]", "Solar contribution"
    if result_name == "emissions_reduction":
        if ref_amount < 5000:
            return 1, "Emissions reduction [CO2 kg]", "Emissions mitigated"
        else:
            return 1/1000, "Emissions reduction [CO2 tonne]", "Emissions mitigated"
    if result_name == "consumption_reduction":
        assert consumption_units in [ "J", "kg" ]
        if consumption_units == "J":
            factor_kWh = 1/3.6e6
            ref_amount = ref_amount * factor_kWh
            if ref_amount < 5000:
                factor = 1
                units = 'kWh'
            elif ref_amount >= 5000 and ref_amount < 5000000:
                factor = 1e-3
                units = 'MWh'
            else:
                factor = 1e-6
                units = 'GWh'
            return factor_kWh * factor, f"Consumption reduction [{units}]", "Consumption reduction"
        else:
            if ref_amount < 5000:
                return 1, "Consumption reduction [kg]", "Consumption reduction"
            else:
                return 1/1000, "Consumption reduction [tonne]", "Consumption reduction"
    if result_name == "safety_shutdown_time":
        return 1/3600, "Safety shutdown time [h]", "Safety shutdown time"
    if result_name == "convergence_rate":
        return 100, "Convergence rate [%]", "Convergence rate"

class GridResult:
    
    def __init__(self, parameter_names, parameter_values, grid_values, consumption_units ):
        
        # Validate arguments
        
        if not type( parameter_names in [ str, list ] ):
            raise TypeError(f"GridResult: Argument 'parameter_names' must be either a string or a list, not {type(parameter_names)}.")
        
        if not (consumption_units in [ "J", "kg" ] ):
            raise ValueError("GridResult: Argument 'consumption_units' must be one of the strings: 'J' and 'kg'.")
        
        self._consumption_units = consumption_units
        
        if type( parameter_names ) is str or len( parameter_names ) == 1:
            if type( parameter_names ) is str:
                parameter_names = [ parameter_names ]
            self._n_dim = 1
        else:
            self._n_dim = 2
        
        if not all( [ type( parameter_name ) is str for parameter_name in parameter_names ] ):
            raise TypeError("GridResult: Elements in 'parameter_names' must be strings.")
            
        for parameter_name in parameter_names:
            if not parameter_name in accepted_grid_parameters:
                raise ValueError(f"GridResult: Unrecognized parameter: {parameter_name}")
        
        if type( parameter_values ) is not list:
            raise TypeError("GridResult: Argument 'parameter_values' must be a list.")
        
        if type( grid_values ) is not list:
            raise TypeError("GridResult: Argument 'grid_values' must be a list.")
        
        if self._n_dim == 2:
            if not ( len( parameter_values ) == 2 and type( parameter_values[0] ) is list and type( parameter_values[1] ) is list ):
                raise ValueError("GridResult: Argument 'parameter_values' is expected to be a list of two lists.")
            if not all( [ 
                    
                    type( grid_values ) is list,
                    len( grid_values ) == len( parameter_values[ 0 ] ),
                    all( [ type( value ) is list for value in grid_values ] ),
                    all( [ len( value ) == len( parameter_values[ 1 ] ) for value in grid_values ] ),
                    all( [ all( [ type( element ) is dict for element in grid_value_list ] ) for grid_value_list in grid_values ] ) ] ):
                
                raise ValueError("GridResult: Argument 'grid_values' must be a list of lists of dictionaries. The expected dimensions of the array are given by 'parameter_values'.")
            
            if not all( [ all( [ all( [ type( dictionary[ element ] ) in [ float, int ] for element in dictionary ] ) for dictionary in grid_value_list ] ) for grid_value_list in grid_values ] ):
                raise TypeError("The values in the dictionaries contained in 'grid_values' must be 'float' or 'int'.")

        else:
            
            if len( parameter_values ) != len( grid_values ):
                raise ValueError("GridResult: Arguments 'parameter_values' and 'grid_values' must have the same length.")
            if not all( [ type( element ) is dict for element in grid_values ] ):
                raise ValueError("GridResult: Argument 'grid_values' must be a list of dictionaries. Its length must be equal to that of 'parameter_values'.")
            if not all( [ all( [ type( dictionary[ element ] ) in [ float, int ] for element in dictionary ] ) for dictionary in grid_values ] ):
                raise TypeError("The values in the dictionaries contained in 'grid_values' must be 'float' or 'int'.")
                
        self._parameter_names = parameter_names
        self._parameter_values = parameter_values
        self._grid_values = grid_values
        
    def get_result( self, result_name, parameter_value = None, **kwargs ):
        
        if parameter_value is None and kwargs == {}:
            
            if self._n_dim == 1:
                raise TypeError("GridResult.get_result: Either parameter_value or **kwargs must be provided.")
            if self._n_dim == 2:
                raise TypeError("GridResult.get_result: **kwargs must be provided.")
        
        if parameter_value is not None and ( not kwargs == {} ):
            raise TypeError("GridResult.get_result: parameter_value and **kwargs cannot be provided together.")
        
        if type( result_name ) is not str:
            raise TypeError("GridResult.get_result: Argument 'result_name' must be a string.")
        
        if self._n_dim == 2 and parameter_value is not None:
            raise TypeError("GridResult.get_result: Argument 'parameter_value' can only be provided for one-dimensional grids.")
        
        if self._n_dim == 2:
            
            if not len( kwargs ) == 2:
                raise ValueError("GridResult.get_result: kwargs must contain two parameters for two-dimensional grids.")
            
            for name in kwargs:
                if not name in self._parameter_names:
                    raise ValueError(f"GridResult.get_result: keyword argument '{name}' was not recognized as one of the parameters used to generate the grid.")
                parameter_index = self._parameter_names.index( name )
                parameter_values = self._parameter_values[ parameter_index ]
                
                if not kwargs[ name ] in parameter_values:
                    raise ValueError(f"GridResult.get_result: The value of {name} (={kwargs[ name ]}) is not one of the values that were used to generate the grid: {parameter_values}")
            
            parameter_value_0 = kwargs[ self._parameter_names[ 0 ] ]
            parameter_value_1 = kwargs[ self._parameter_names[ 1 ] ]
            
            parameter_index_0 = self._parameter_values[ 0 ].index( parameter_value_0 )
            parameter_index_1 = self._parameter_values[ 1 ].index( parameter_value_1 )
            
            return self._grid_values[ parameter_index_0 ][ parameter_index_1 ]
        
        assert self._n_dim == 1
        
        if parameter_value is not None:
            if not parameter_value in self._parameter_values:
                raise ValueError(f"GridResult.get_result: The value of 'parameter_value' (={parameter_value}) is not one of the values that were used to generate the grid: {self._parameter_values}")
            
            return self._grid_values[ self._parameter_values.index( parameter_value ) ]
        
        if not len( kwargs ) == 1:
            raise TypeError(f"GridResult.get_result: Only one element is expected in **kwargs and {len(kwargs)} were provided.")
        
        name = list( kwargs.keys() )[0]
        
        if not name == self._parameter_names[ 0 ]:
            raise TypeError(f"GridResult.get_result: Keyword argument provided ({name}) must be the same as the parameter that was used to generate the grid: {self._parameter_names[ 0 ]}")
        
        if not kwargs[ name ] in self._parameter_values:
            raise ValueError(f"GridResult.get_result: The value of {name} (={kwargs[ name ]}) is not one of the values that were used to generate the grid: {self._parameter_values}")
        
        return self._grid_values[ self._parameter_values.index( kwargs[ name ] ) ]
    
    def plot(
            
            self,
            result_name,
            x_axis_parameter = None,
            *,
            filepath = None,
            ax = None,
            rotate_xticks = None,
            legend_outside = None, ):
        
        if rotate_xticks is not None:
            if not ( type( rotate_xticks ) is bool or rotate_xticks in [ 0, 1 ] ):
                raise TypeError("GridResult.plot: Argument 'rotate_xticks' must be a boolean value.")
            rotate_xticks = bool( rotate_xticks )
        
        if legend_outside is not None:
            if not ( type( legend_outside ) is bool or legend_outside in [ 0, 1 ] ):
                raise TypeError("GridResult.plot: Argument 'legend_outside' must be a boolean value.")
            legend_outside = bool( legend_outside )
        
        if ax is not None and filepath is not None:
            raise TypeError("GridResult.plot: Arguments 'ax' and 'filepath' cannot be specified at the same time.")
        
        if self._n_dim == 2:
            
            if x_axis_parameter is None:
                raise TypeError("GridResult.plot: Argument 'x_axis_parameter' must be provided for 2D grids.")
            
            from .plot import _plot_2D
            
            try:
                grid = [ [ dictionary[ result_name ] for dictionary in grid_value_list ] for grid_value_list in self._grid_values ]
            except KeyError:
                raise KeyError( f"GridResult.plot: Result name not found: {result_name}." )
            
            ref_amount = max( [ max( grid_row ) for grid_row in grid ] )
            
            factor, y_label_name, fig_title = result_data(result_name, ref_amount, self._consumption_units)
            
            grid = [ [ factor * value for value in grid_row ] for grid_row in grid ]
            
            official_param_names = [
                
                accepted_grid_parameters[ self._parameter_names[ 0 ] ],
                accepted_grid_parameters[ self._parameter_names[ 1 ] ] ]
            
            return _plot_2D(
                
                self._parameter_names,
                self._parameter_values,
                grid,
                y_label_name,
                official_param_names,
                fig_title,
                filepath,
                ax,
                x_axis_parameter,
                rotate_xticks,
                legend_outside, )
        
        else:
            
            assert self._n_dim == 1
            
            from .plot import _plot_1D
            
            try:
                grid = [ dictionary[ result_name ] for dictionary in self._grid_values ]
            except KeyError:
                raise KeyError( f"GridResult.plot: Result name not found: {result_name}." )
            
            ref_amount = max( grid )
            
            factor, y_label_name, fig_title = result_data(result_name, ref_amount, self._consumption_units)
            
            grid = [ factor * value for value in grid ]
            
            return _plot_1D(
                
                self._parameter_values,
                grid,
                y_label_name,
                accepted_grid_parameters[ self._parameter_names[ 0 ] ],
                fig_title,
                filepath,
                ax,
                rotate_xticks, )
        
    def bar_plot( 
            
            self,
            result_name,
            
            *,
            
            filepath = None,
            ax = None,
            grouping_parameter = None,
            rotate_xticks = None,
            legend_outside = None, ):
        
        if rotate_xticks is not None:
            if not ( type( rotate_xticks ) is bool or rotate_xticks in [ 0, 1 ] ):
                raise TypeError("GridResult.bar_plot: Argument 'rotate_xticks' must be a boolean value.")
            rotate_xticks = bool( rotate_xticks )
        
        if legend_outside is not None:
            if not ( type( legend_outside ) is bool or legend_outside in [ 0, 1 ] ):
                raise TypeError("GridResult.bar_plot: Argument 'legend_outside' must be a boolean value.")
            legend_outside = bool( legend_outside )
        
        if ax is not None and filepath is not None:
            raise TypeError("GridResult.bar_plot: Arguments 'ax' and 'filepath' cannot be specified at the same time.")
        
        if self._n_dim == 2:
            
            from .plot import _bar_plot_2D
            
            try:
                grid = [ [ dictionary[ result_name ] for dictionary in grid_value_list ] for grid_value_list in self._grid_values ]
            except KeyError:
                raise KeyError( f"GridResult.bar_plot: Result name not found: {result_name}." )
            
            ref_amount = max( [ max( grid_row ) for grid_row in grid ] )
            
            factor, y_label_name, fig_title = result_data(result_name, ref_amount, self._consumption_units)
            
            grid = [ [ factor * value for value in grid_row ] for grid_row in grid ]
            
            official_param_names = [
                
                accepted_grid_parameters[ self._parameter_names[ 0 ] ],
                accepted_grid_parameters[ self._parameter_names[ 1 ] ] ]
            
            return _bar_plot_2D(
                
                self._parameter_names,
                self._parameter_values,
                grid,
                y_label_name,
                official_param_names,
                fig_title,
                filepath,
                ax,
                grouping_parameter,
                rotate_xticks,
                legend_outside, )
        
        else:
            
            assert self._n_dim == 1
            
            from .plot import _bar_plot_1D
            
            try:
                grid = [ dictionary[ result_name ] for dictionary in self._grid_values ]
            except KeyError:
                raise KeyError( f"GridResult.bar_plot: Result name not found: {result_name}." )
            
            ref_amount = max( grid )
            
            factor, y_label_name, fig_title = result_data(result_name, ref_amount, self._consumption_units)
            
            grid = [ factor * value for value in grid ]
            
            return _bar_plot_1D(
                
                self._parameter_values,
                grid,
                y_label_name,
                accepted_grid_parameters[ self._parameter_names[ 0 ] ],
                fig_title,
                filepath,
                ax,
                rotate_xticks, )
    
    def grid_2D_plot(
            
            self,
            result_name,
            
            *,
            
            ax = None,
            filepath = None,
            cmap = None,
            rotate_xticks = None, ):
        
        from .plot import _grid_2D_plot
        
        if self._n_dim != 2:
            raise TypeError("GridResult: Method 'grid_2D_plot' is only available for two-dimensional GridResult instances.")
        
        if rotate_xticks is not None:
            if not ( type( rotate_xticks ) is bool or rotate_xticks in [ 0, 1 ] ):
                raise TypeError("GridResult.grid_2D_plot: Argument 'rotate_xticks' must be a boolean value.")
            rotate_xticks = bool( rotate_xticks )
        
        if ax is not None and filepath is not None:
            raise TypeError("GridResult.grid_2D_plot: Arguments 'ax' and 'filepath' cannot be specified at the same time.")
        
        try:
            grid = [ [ dictionary[ result_name ] for dictionary in grid_value_list ] for grid_value_list in self._grid_values ]
        except KeyError:
            raise KeyError( f"GridResult.grid_2D_plot: Result name not found: {result_name}." )
        
        ref_amount = max( [ max( grid_row ) for grid_row in grid ] )
        
        factor, result_label, title = result_data( result_name, ref_amount, self._consumption_units )
        
        grid = [ [ factor * value for value in grid_row ] for grid_row in grid ]
        
        label_1 = accepted_grid_parameters[ self._parameter_names[ 0 ] ]
        label_2 = accepted_grid_parameters[ self._parameter_names[ 1 ] ]
        
        return _grid_2D_plot(
            
            self._parameter_values,
            grid,
            result_label,
            title,
            label_1,
            label_2,
            ax,
            filepath,
            cmap,
            rotate_xticks, )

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
    
    This system also has a "safety shutdown controller". This controller
    shuts down the solar field (actually, the pump that propels the heat transfer
    fluid through the solar field) when a certain maximum temperature has been
    reached inside the tank.
    
    Parameters
    ----------
    operating_conditions : :doc:`OperatingConditions </operating_conditions/operating_conditions>`
        Object that contains the conditions under which the system operates during a
        typical year. The information stored in this object encompasses both
        meteorological- and thermal demand conditions.
    
    solar_field : :doc:`SolarField </devices/solar/solar_field_class>`
        Solar field of the thermal system
    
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
        from the solar field. If not provided, a heat exchanger with 85% nominal
        effectiveness is assumed.
    
    HX2 : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`, optional
        Heat exchanger through which the thermal load gets heated with thermal energy
        from the storage tank. If not provided, a heat exchanger with 85% nominal
        effectiveness is assumed.
    
    min_irradiance : float, optional
        Minimal irradiance value (W/m2) with which the solar field
        (actually, the pump that propels the heat transfer
        fluid through the solar field) starts to operate.
    
    solar_field_pump : :doc:`Pump </devices/pump/pump>`, optional
        Pump that propels the heat transfer fluid through the solar field.
        If not provided, it is sized considering the features of the solar field.
    
    tank_charge_pump : :doc:`Pump </devices/pump/pump>`, optional
        Pump that propels the fluid stored in the storage tank through the
        heat exchanger `HX1` in order to charge the tank with thermal energy
        from the solar field. If not provided, it is sized considering the
        features of the solar field's pump.
    
    tank_discharge_pump : :doc:`Pump </devices/pump/pump>`, optional
        Pump that propels the fluid stored in the storage tank through the
        heat exchanger `HX2` in order to heat the thermal load with energy from
        the tank. If not provided, it is sized considering the
        thermal load.
    
    tank_max_temp : float, optional
        Temperature (°C) that the tank has to reach in order for the solar field
        to stop operating. It is the maximum temperature allowed for the storage
        tank. If not provided, it is determined based on the temperature of the
        thermal load.
    
    shutdown_hysteresis_dT : float, optional
        Difference between the internal temperature of the storage tank
        at which the solar field stops operating (`tank_max_temp`) and the temperature
        at which the solar field starts operating again. E.g. if `tank_max_temp` is set
        to 100 (°C) and `shutdown_hysteresis_dT` is set to `5.0` (°C), the solar field
        will stop operating when the tank reaches 100 °C, and will start operating
        again when the tank's temperature drops below 95 °C.
        If not provided, it defaults to `5.0`.
    
    tank_charge_controller : bool, optional
        If this parameter is set to `True`, a controller will be implemented to manage
        the flow propelled by `tank_charge_pump`, i.e., the flow that is extracted from
        the tank to charge it with energy from the solar field. This controller works the following way:
        when the solar field is not producing enough power to heat that flow more than a certain
        **minimum temperature change**, the pump reduces the flowrate it produces
        in order to keep the temperature change of the flow at that minimum level.
        This avoids unnecessary fluid circulation inside the tank, which contributes
        to improve its stratification. The **minimum temperature change** just mentioned is
        defined with the parameter `tank_charge_min_dT`. If the parameter is set to `False`,
        the pump will operate with its rated flowrate, only when pump of the solar field
        is operating as well. The drawback of setting this
        parameter to `True` is that it considerably increases the simulation time.
        If not provided, this parameter is set to `False`.
    
    tank_charge_min_dT : float, optional
        Minimum temperature increase expected for the flow moved by `tank_charge_pump`.
        See the parameter `tank_charge_controller` for more details. This parameter
        is only taken into account when `tank_charge_controller` is set to `True`.
        If not provided, it defaults to `5` (°C).
    
    tank_discharge_turnon_dT : float, optional
        Minimum temperature difference (°C) between the storage tank
        and the thermal load flow, so that the pump that heats the load flow
        (parameter `tank_discharge_pump`) starts to operate. If not provided, it
        is defined as `operating_conditions.min_dT/3`.
    
    tank_discharge_turnoff_dT : float, optional
        Tank-to-load temperature difference (°C) below which the pump
        that heats the load flow (parameter `tank_discharge_pump`)
        gets turned off. If not provided, it is defined as `tank_discharge_turnon_dT/3`.
        This parameter can only be provided if `tank_discharge_turnon_dT` is provided
        as well.
    
    relative_tolerance : float, optional
        Relative tolerance value that will be assigned to all devices of the system
        through the method `Device.set_convergence_criteria`. Temperature tolerance
        is based on the same value, setting the argument `temp_normalization_range`
        of the same method to `operating_conditions.min_dT`.
    
    max_iterations : int, optional
        Maximum number of iterations allowed in each simulation time step.
        When the number of iterations performed for the same time step reaches
        this value, iterations are interrupted and the simulation proceeds to the
        next time step. Allowed range: `10 <= max_iterations <= 1000`. If not provided,
        it defaults to `400`.
        
    Attributes
    ----------
    solar_field : :doc:`SolarField </devices/solar/solar_field_class>`
        Instance of sercpy.devices.SolarField
        that represents the solar field of the system.
    
    storage_tank : :doc:`StorageTank </devices/storage/storagetank_class>`
        Instance of sercpy.devices.StorageTank
        that represents the energy storage tank of the system.
    
    conventional_heater : :doc:`AutomaticBoiler </devices/boiler/automatic_boiler_class>`
        Instance of sercpy.devices.AutomaticBoiler
        that represents the auxiliary heater of the system.
    
    auxiliary_heater : :doc:`AutomaticBoiler </devices/boiler/automatic_boiler_class>`
        Alias for `conventional_heater`.
    
    HX1 : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`
        Instance of sercpy.devices.HeatExchanger that represents the 
        heat exchanger where energy gets
        passed from the solar field to the storage tank.
    
    HX2 : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`
        Instance of sercpy.devices.HeatExchanger that represents the
        heat exchanger where energy gets passed from
        the storage tank to the thermal load.
    
    solar_controller : :doc:`SolarController </devices/controller/solarcontroller>`
        Controller that manages the operation of the solar field.
    
    load_temp_controller : :doc:`LoadTempController </devices/controller/loadtempcontroller>`
        Controller that manages the flowrate that is extracted from the storage
        tank to deliver energy to the thermal load flow.
    
    tank_charge_controller : :doc:`TankChargeController </devices/controller/tankchargecontroller>`
        Controller that manages the flowrate that is extracted from the storage
        tank to be heated by the solar field. If this controller is not being
        used, this attribute is `None`.
    
    safety_shutdown_controller : :doc:`ExcessTempShutDown </devices/controller/excesstempshutdown>`
        Controller that shuts down the solar field to prevent the
        storage tank from reaching excessive temperatures.
    
    Methods
    -------
    run
        Inherited; see :doc:`Simulation.run </simulation/simulation_methods/run>`.
    
    """
    
    def __init__(
            
            self, *,
            
            operating_conditions,
            solar_field,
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
            tank_discharge_turnon_dT = None,
            tank_discharge_turnoff_dT = None,
            relative_tolerance = None,
            max_iterations = None, ):
        
        # Check that solar_field, operating_conditions, and conventional_heater have been correctly provided.
        
        if not isinstance(solar_field, SolarField):
            raise TypeError("HeatingSystem1: Argument 'solar_field' must be an instance of sercpy.devices.SolarField.")
        
        if not isinstance( operating_conditions, OperatingConditions ):
            raise TypeError("HeatingSystem1: Argument 'operating_conditions' must be an instance of sercpy.operating_conditions.OperatingConditions.")
            
        if conventional_heater is not None:
            if not isinstance( conventional_heater, Boiler ):
                raise TypeError("HeatingSystem1: Argument 'conventional_heater' must be an instance of sercpy.devices.AutomaticBoiler.")
                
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
            
            tank_mode = 'auto'
            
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
            tank_mode = 'manual'
            if not isinstance(storage_tank, StorageTank):
                raise TypeError("HeatingSystem1: Argument 'storage_tank' must be an instance of sercpy.devices.StorageTank.")
            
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
        
        if solar_field_pump is None:
            
            # Define solar field's heat transfer fluid
            solar_field_fluid_T_ref = ( tank_max_temp + operating_conditions.min_Tin ) / 2 + 10
            if tank_max_temp > 105:
                solar_field_fluid_name = 'therminol 66'
            else:
                solar_field_fluid_name = 'Ethylene Glycol 30%'
            solar_field_fluid = Fluid( solar_field_fluid_name, T_ref = solar_field_fluid_T_ref )
            
            # Define solar field's rated flowrate
            solar_field_rated_flowrate = solar_field.rated_flowrate * 4184 / solar_field_fluid.cp_ref
            
            # Define solar field's pump
            solar_field_pump = Pump( solar_field_fluid, solar_field_rated_flowrate )
            
        if not isinstance( solar_field_pump, Pump ):
            raise TypeError("HeatingSystem1: Argument 'solar_field_pump' must be an instance of sercpy.devices.Pump.")
        
        if tank_charge_pump is None:
            tank_charge_rated_flowrate = solar_field_pump.rated_flowrate * solar_field_pump.fluid.cp_ref / storage_tank.stored_fluid.cp_ref
            tank_charge_pump = Pump( storage_tank.stored_fluid, tank_charge_rated_flowrate )
            
        else:
            if tank_mode == 'auto':
                raise TypeError("HeatingSystem1: It is not allowed to specify `tank_charge_pump` if `storage_tank` is not specified.")
        
            if not isinstance( tank_charge_pump, Pump ):
                raise TypeError("HeatingSystem1: Argument 'tank_charge_pump' must be an instance of sercpy.devices.Pump.")
                
            if tank_charge_pump.fluid is not storage_tank.stored_fluid:
                raise TypeError("HeatingSystem1: 'tank_charge_pump.fluid' and 'storage_tank.stored_fluid' must be the same instance of sercpy.fluids.Fluid.")
        
        if tank_discharge_pump is None:
            
            # Rated flowrate for the pump that heats the thermal load flow is based on the 90th percentile of the thermal load flowrates
            load_90th_percentile_flowrate = float( np.percentile( operating_conditions.to_df()[ 'flowrate' ] , 90 ) )
            tank_discharge_rated_flowrate = load_90th_percentile_flowrate * operating_conditions.fluid.cp_ref / storage_tank.stored_fluid.cp_ref
            tank_discharge_pump = Pump( storage_tank.stored_fluid, tank_discharge_rated_flowrate )
            
        else:
            if tank_mode == 'auto':
                raise TypeError("HeatingSystem1: It is not possible to specify `tank_discharge_pump` if `storage_tank` is not specified.")
        
            if not isinstance( tank_discharge_pump, Pump ):
                raise TypeError("HeatingSystem1: Argument 'tank_discharge_pump' must be an instance of sercpy.devices.Pump.")
                
            if tank_discharge_pump.fluid is not storage_tank.stored_fluid:
                raise TypeError("HeatingSystem1: 'tank_discharge_pump.fluid' and 'storage_tank.stored_fluid' must be the same instance of sercpy.fluids.Fluid.")
        
        if HX1 is None:
            HX1 = HeatExchanger(
                rated_effectiveness = 0.85,
                rated_flowrate_source = solar_field_pump.rated_flowrate,
                rated_flowrate_load = tank_charge_pump.rated_flowrate,
                fluid_source = solar_field_pump.fluid,
                fluid_load = tank_charge_pump.fluid )
        
        if not isinstance(HX1, HeatExchanger):
            raise TypeError("HeatingSystem1: Argument 'HX1' must be an instance of sercpy.devices.HeatExchanger.")
        
        if HX2 is None:
            HX2 = HeatExchanger(
                rated_effectiveness = 0.85,
                rated_flowrate_source = tank_discharge_pump.rated_flowrate,
                rated_flowrate_load = operating_conditions.max_flowrate,
                fluid_source = tank_discharge_pump.fluid,
                fluid_load = operating_conditions.fluid )
        
        if not isinstance(HX2, HeatExchanger):
            raise TypeError("HeatingSystem1: Argument 'HX2' must be an instance of sercpy.devices.HeatExchanger.")
        
        # Initialize system inlet
        # One inlet is for the system operating with the solar installation
        # The other inlet is for the control system (boiler only)
        system_inlet_solar = SystemInlet()
        system_inlet_control = SystemInlet()
        
        # Set connections between the system's components
        solar_field.set_connections( inlet = solar_field_pump.outlet )
        solar_field_pump.set_connections( inlet = HX1.outlet_source )
        HX1.set_connections( inlet_source = solar_field.outlet, inlet_load = tank_charge_pump.outlet )
        tank_charge_pump.set_connections( inlet = storage_tank.outlet_1 )
        storage_tank.set_connections( inlet_1 = HX1.outlet_load, inlet_2 = HX2.outlet_source )
        tank_discharge_pump.set_connections( inlet = storage_tank.outlet_2 )
        HX2.set_connections( inlet_source = tank_discharge_pump.outlet, inlet_load = system_inlet_solar.outlet )
        auxiliary_heater.set_connections( inlet = HX2.outlet_load )
        conventional_heater.set_connections( inlet = system_inlet_control.outlet )
        
        if shutdown_hysteresis_dT is None:
            shutdown_hysteresis_dT = 5
        else:
            try:
                shutdown_hysteresis_dT = float( shutdown_hysteresis_dT )
            except:
                raise TypeError("HeatingSystem1: Argument 'shutdown_hysteresis_dT' must be convertible to type 'float'.")
            if not shutdown_hysteresis_dT > 0:
                raise ValueError("HeatingSystem1: Argument 'shutdown_hysteresis_dT' must be larger than zero.")
        
        safety_shutdown_controller = ExcessTempShutDown(
            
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
            safety_shutdown = safety_shutdown_controller )
        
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
            
            system_inlet_solar, # 0
            safety_shutdown_controller, # 1
            solar_controller, # 2 
            solar_field, # 3
            solar_field_pump, # 4
            HX1, # 5
            tank_charge_pump, # 6
            storage_tank, # 7
            tank_discharge_pump, # 8
            HX2, # 9
            auxiliary_heater, # 10
            system_inlet_control, # 11
            conventional_heater, # 12
            tank_to_load_controller, #13
            
            ]
        
        if tank_charge_controller:
            
            devices_list = devices_list + [
                
                tank_to_SF_controller, # 14
                
                 ]
        
        if max_iterations is None:
            max_iterations = 400
        else:
            if not _is_integer( max_iterations ):
                raise TypeError("HeatingSystem1: Argument 'max_iterations' must be an integer value.")
            max_iterations = int( max_iterations )
            if not ( max_iterations >= 10 and max_iterations <= 1000 ):
                raise ValueError("HeatingSystem1: Argument 'max_iterations' must be in the range 10 <= max_iterations <= 1000.")
        
        def time_step_recording_function( simulation_result ):
            '''
            Function that gathers the relevant results of a simulation time
            step and stores them in a `SimulationResult` instance.
            
            Parameters
            ----------
            simulation_result : SimulationResult
                Instance of sercpy.simulation.SimulationResult.
            
            Returns
            -------
            None.
            
            '''
            
            # All variables with the suffix 'with_solar' refer to the case
            # in which a solar thermal system is used along with a conventional heater
            
            # All variables with the suffix 'with_solar' refer to the case
            # in which only a conventional heater is used as energy source
            
            # The term "heater" is used for the conventional heater
            
            simulation_result.record_results(
                
                # Power produced by the solar field
                solar_field_power = HX1.useful_power,
                
                # Power coming from the solar thermal system being delivered
                # to the thermal load
                solar_power_to_load = HX2.useful_power,
                
                # Heater consumption (electricity or fuel)
                heater_consumption_with_solar = auxiliary_heater.consumption_rate,
                heater_consumption_without_solar = conventional_heater.consumption_rate,
                
                # Heater useful power (i.e. thermal power delivered to the flow)
                heater_power_with_solar = auxiliary_heater.useful_power,
                heater_power_without_solar = conventional_heater.useful_power,
                
                # Emissions produced by the conventional heater
                heater_emissions_with_solar = auxiliary_heater.emission_rate,
                heater_emissions_without_solar = conventional_heater.emission_rate,
                
                # Whether the solar thermal system is out of operation to avoid
                # overheating of the system
                safety_shutdown = 1*( safety_shutdown_controller.control_signal == 0 )
                
                )
        
        super().__init__( operating_conditions, devices_list, time_step_recording_function, max_iterations, relative_tolerance )
        
    @property
    def solar_field(self):
        """
        Instance of sercpy.devices.SolarField
        that represents the solar field of the system.
        """
        return self.devices_list[ 3 ]
    
    @property
    def storage_tank(self):
        """
        Instance of sercpy.devices.StorageTank
        that represents the energy storage tank of the system.
        """
        return self.devices_list[ 7 ]
    
    @property
    def conventional_heater(self):
        """
        Instance of sercpy.devices.AutomaticBoiler
        that represents the auxiliary heater of the system.
        """
        return self.devices_list[ 12 ]
    
    @property
    def auxiliary_heater(self):
        """
        Instance of sercpy.devices.AutomaticBoiler
        that represents the auxiliary heater of the system.
        """
        return self.conventional_heater
    
    @property
    def HX1(self):
        """
        Instance of sercpy.devices.HeatExchanger that represents the 
        heat exchanger where energy gets
        passed from the solar field to the storage tank.
        """
        return self.devices_list[ 5 ]
    
    @property
    def HX2(self):
        """
        Instance of sercpy.devices.HeatExchanger that represents the
        heat exchanger where energy gets passed from
        the storage tank to the thermal load.
        """
        return self.devices_list[ 9 ]
    
    @property
    def solar_controller(self):
        """
        Controller that manages the operation of the solar field.
        """
        return self.devices_list[ 2 ]
    
    @property
    def load_temp_controller(self):
        """
        Controller that manages the flowrate that is extracted from the storage
        tank to deliver energy to the thermal load flow.
        """
        return self.devices_list[ 13 ]
    
    @property
    def tank_charge_controller(self):
        """
        Controller that manages the flowrate that is extracted from the storage
        tank to be heated by the solar field. If this controller is
        used in the system, this attribute is `None`.
        """
        if len( self.devices_list ) == 15:
            return self.devices_list[ 14 ]
        return None
    
    @property
    def safety_shutdown_controller(self):
        """
        Controller that shuts down the solar field to prevent the
        storage tank from reaching excessive temperatures.
        """
        return self.devices_list[ 1 ]
    
    def _record_original_parameters(self, parameter_names):
        
        if "tank_volume" in parameter_names:
            self._tank_volume_original = self.storage_tank.volume
        
        if "tank_n_nodes" in parameter_names:
            self._tank_n_nodes_original = self.storage_tank.n_nodes
        
        if "total_colls" in parameter_names:
            self._total_colls_original = self.solar_field.total_colls
        
        if "time_step_min" in parameter_names:
            self._time_step_min_original = self.operating_conditions.time_step_min
        
    def _recover_original_parameters(self, parameter_names ):
        
        if "tank_volume" in parameter_names:
            self.storage_tank.change_geometry(
                volume = self._tank_volume_original,
                keep_constant = "aspect_ratio" )
            delattr( self, "_tank_volume_original" )
        
        if "tank_n_nodes" in parameter_names:
            self.storage_tank.n_nodes = self._tank_n_nodes_original
            delattr( self, "_tank_n_nodes_original" )
        
        if "total_colls" in parameter_names:
            self.solar_field.total_colls = self._total_colls_original
            delattr( self, "_total_colls_original" )
        
        if "time_step_min" in parameter_names:
            self.operating_conditions.time_step_min = self._time_step_min_original
            delattr( self, "_time_step_min_original" )
    
    def _adjust_parameter( self, parameter_name, value ):
        
        if parameter_name in [ 
                
                "tank_volume", ]:
            
            try:
                value = float(value)
            except:
                raise TypeError(f"HeatingSystem1.compute_grid: '{parameter_name}' values must be convertible to type 'float'.")
            if not value > 0:
                raise ValueError(f"HeatingSystem1.compute_grid: '{parameter_name}' values must be > 0.")
                
        if parameter_name in [
                
                "total_colls",
                "time_step_min",
                "tank_n_nodes", ]:
            
            if not _is_integer( value ):
                raise TypeError(f"HeatingSystem1.compute_grid: '{parameter_name}' values must an integer value.")
            value = int( value )
            if not value > 0:
                raise ValueError(f"HeatingSystem1.compute_grid: '{parameter_name}' values must be > 0.")
        
        if parameter_name == "tank_volume":
            
            self.storage_tank.change_geometry(
                volume = value,
                keep_constant = "aspect_ratio" )
        
        if parameter_name == "total_colls":
            self.solar_field.total_colls = value
        
        if parameter_name == "time_step_min":
            self.operating_conditions.time_step_min = value
        
        if parameter_name == "tank_n_nodes":
            self.storage_tank.n_nodes = value
    
    def compute_grid(self, param_values, verbose = False, **run_params ):
        
        if type( param_values ) is not dict:
            raise TypeError("HeatingSystem1.compute_grid: Argument 'param_values' is expected to be a dictionary.")
        
        if not len( param_values ) in [ 1, 2 ]:
            raise ValueError("HeatingSystem1.compute_grid: Argument 'param_values' must have a length of 1 or 2.")
        
        for key in param_values:
            if type( key ) is not str:
                raise TypeError(f"HeatingSystem1.compute_grid: The keys in 'param_values' are expected to be strings. Type provided: {type(key)}")
            if not key in accepted_grid_parameters:
                raise ValueError(f"HeatingSystem1.compute_grid: Parameter name not recognized: {key}. Accepted paramter names are: {accepted_grid_parameters}")
            if not type( param_values[ key ] ) in [ list, np.ndarray ]:
                raise TypeError("HeatingSystem1.compute_grid: Objects inside the dictionary 'param_values' must be lists or np.ndarray.")
        
        if not ( type(verbose) is bool or verbose in [ 0, 1 ] ):
            raise TypeError( "HeatingSystem1.compute_grid: Argument 'verbose' must be a boolean value." )
        verbose = bool( verbose )
        
        parameter_names = list( param_values.keys() )
        
        self._record_original_parameters( parameter_names )
        
        # Test parameter values provided
        for parameter_name in parameter_names:
            for value in param_values[ parameter_name ]:
                try:
                    self._adjust_parameter( parameter_name , value)
                except:
                    self._recover_original_parameters( parameter_names )
                    raise ValueError( f"HeatingSystem1.compute_grid: Parameter '{ parameter_name }' could not be set to the value: {value}" )
        
        parameter_values = [  ]
        for parameter_name in parameter_names:
            if isinstance( param_values[ parameter_name ], np.ndarray ):
                if parameter_name in [
                        
                        "total_colls",
                        "time_step_min",
                        "tank_n_nodes", ]:
                    
                    parameter_values.append( param_values[ parameter_name ].astype( int ).tolist() )
                else:
                    parameter_values.append( param_values[ parameter_name ].astype( float ).tolist() )
            
            else:
                parameter_values.append( param_values[ parameter_name ] )
        
        for i in range( len( parameter_values ) ):
            parameter_values[ i ] = sorted( parameter_values[ i ] )
        
        result = []
        
        if len( parameter_names ) == 2:
            
            total_simulations = len( parameter_values[ 0 ] ) * len( parameter_values[ 1 ] )
            sim_counter = 0
            
            for value_1 in parameter_values[0]:
                
                self._adjust_parameter(  parameter_names[0] , value_1 )
                row = [  ]
                
                for value_2 in parameter_values[1]:
                    
                    self._adjust_parameter(  parameter_names[1] , value_2 )
                    sim_counter += 1
                    
                    try:
                    
                        simulation_result = self.run( **run_params )
                        
                        row.append( {
                            
                            "simulation_time" : simulation_result.simulation_time,
                            "solar_fraction" : simulation_result.solar_fraction,
                            "solar_contribution" : simulation_result.solar_contribution,
                            "emissions_reduction" : simulation_result.emissions_reduction,
                            "consumption_reduction" : simulation_result.consumption_reduction,
                            "safety_shutdown_time" : simulation_result.safety_shutdown_time,
                            "convergence_rate" : simulation_result.convergence_rate } )
                        
                        if verbose:
                            print( f"Simulation {sim_counter}/{total_simulations} ready." )
                        
                    except Exception as error:
                        
                        row.append( {
                            
                            "simulation_time" : np.nan,
                            "solar_fraction" : np.nan,
                            "solar_contribution" : np.nan,
                            "emissions_reduction" : np.nan,
                            "consumption_reduction" : np.nan,
                            "safety_shutdown_time" : np.nan,
                            "convergence_rate" : np.nan } )
                        
                        warnings.warn( f"Simulation {sim_counter}/{total_simulations} failed with { parameter_names[ 0 ] } = { value_1 }; { parameter_names[ 1 ] } = { value_2 }. The grid will proceed to the next parameter combination. Exception type: { type( error ).__name__ }. Error message: { error }" )
                        
                    self.storage_tank.reset()
                
                result.append( row )
                
        else:
            
            parameter_values = parameter_values[ 0 ]
            
            total_simulations = len( parameter_values )
            sim_counter = 0
            
            for value in parameter_values:
                
                self._adjust_parameter( parameter_names[0] , value )
                sim_counter += 1
                
                try:
                
                    simulation_result = self.run( **run_params )
                    
                    result.append( {
                        
                        "simulation_time" : simulation_result.simulation_time,
                        "solar_fraction" : simulation_result.solar_fraction,
                        "solar_contribution" : simulation_result.solar_contribution,
                        "emissions_reduction" : simulation_result.emissions_reduction,
                        "consumption_reduction" : simulation_result.consumption_reduction,
                        "safety_shutdown_time" : simulation_result.safety_shutdown_time,
                        "convergence_rate" : simulation_result.convergence_rate } )
                    
                    if verbose:
                        print( f"Simulation {sim_counter}/{total_simulations} ready." )
                
                except Exception as error:
                    
                    result.append( {
                        
                        "simulation_time" : np.nan,
                        "solar_fraction" : np.nan,
                        "solar_contribution" : np.nan,
                        "emissions_reduction" : np.nan,
                        "consumption_reduction" : np.nan,
                        "safety_shutdown_time" : np.nan,
                        "convergence_rate" : np.nan } )
                    
                    warnings.warn( f"Simulation {sim_counter}/{total_simulations} failed with {parameter_names[0]} = {value}. The grid will proceed to the next value. Exception type: { type( error ).__name__ }. Error message: { error }" )
                    
                self.storage_tank.reset()
                    
        self._recover_original_parameters( parameter_names )
        
        consumption_units = ( 
            
            "J" * ( self.conventional_heater.consumption_rate_units == "W" ) +
            "kg" * ( self.conventional_heater.consumption_rate_units == "kg/s" ) )
        
        return GridResult(parameter_names, parameter_values, result, consumption_units )