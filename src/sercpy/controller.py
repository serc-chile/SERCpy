# -*- coding: utf-8 -*-
"""
Created on Sat Nov 14 23:18:38 2026

@author: Adrian Riebel Brummer
"""

from .devices import Device

class Controller( Device ):
    """
    Base class to implement a controller.
    
    Class derived from :doc:`Device </devices/device_class>`.
    
    As a base class, this class is not meant to be used directly,
    but to implement inherited classes.
    
    Its default initializing function
    takes no arguments and
    assigns two attributes:
        
        - The attribute `control_signal` is assigned the value `1`.
        - The attribute `convergence`
          (inherited from the class
          :doc:`Device </devices/device_class>`)
          is assigned the value `True`.
          
    As with all device-type classes,
    the method that defines the
    actions performed by the
    controller is the method :doc:`compute_outputs
    </devices/device_methods/compute_outputs>`.
    In order to implement a derived
    `Controller` class, this method should be
    overriden within the new controller's code.
    
    Attributes updated by the method compute_outputs
    ------------------------------------------------
    control_signal : float
        Value in the range 0 - 1 that represents the control signal
        produced by the controller. It should be updated by the method
        `compute_outputs`.
        
    convergence : bool
        Inherited from :doc:`Device </devices/device_class>`.
        
    Methods
    -------
    compute_outputs
        In the base `Controller` class, this method is inherited from
        `Device`, which means that it actually does not do anything.
        To define new controller-type classes, this method should be overriden
        to update the attributes `control_signal` and `convergence`.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria
        of the `Controller` instance inside a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    compute_input_convergence
        Determine whether the inputs received by the `Controller` instance
        in subsequent iterations of a simulation time step have converged.
        See :doc:`Device.compute_input_convergence
        </devices/device_methods/compute_input_convergence>`
        for more details.
    
    update_state
        Method to update the internal state of a
        controller when the time step computations are over.
        See :doc:`Device.update_state
        </devices/device_methods/update_state>`
        for more details.
    
    """
    
    def __init__(self):
        
        self._control_signal = 1
        self._convergence = True
        
    @property
    def control_signal(self):
        """
        Floating point value in the range 0 - 1 that represents the control
        signal produced by the controller.
        """
        if not hasattr( self, "_control_signal" ):
            class_name = self.__class__.__name__
            raise AttributeError(f"{class_name}: Control signal value has not been defined.")
        return self._control_signal
    
    @control_signal.setter
    def control_signal(self, value):
        """
        Floating point value in the range 0 - 1 that represents the control
        signal produced by the controller.
        """
        try:
            value = float( value )
        except:
            raise TypeError("{class_name}: signal value must be a float.")
        if not ( value >= 0 and value <= 1 ):
            raise ValueError("{class_name}: signal value must be in the range 0 <= signal_value <= 1.")
        self._control_signal = value
    
    @property
    def signal_value(self):
        """
        Alias for 'control_signal'.
        Floating point value in the range 0 - 1 that represents the control
        signal produced by the controller.
        """
        return self.control_signal
    
    @signal_value.setter
    def signal_value( self, value ):
        """
        Alias for 'control_signal'.
        Floating point value in the range 0 - 1 that represents the control
        signal produced by the controller.
        """
        self.control_signal = value
    
    @property
    def signal(self):
        """
        Alias for 'control_signal'.
        Floating point value in the range 0 - 1 that represents the control
        signal produced by the controller.
        """
        return self.control_signal
    
    @signal.setter
    def signal(self, value):
        """
        Alias for 'control_signal'.
        Floating point value in the range 0 - 1 that represents the control
        signal produced by the controller.
        """
        self.control_signal = value
        
    def __setattr__(self, name, value):
        
        object.__setattr__(self, name, value)
    
    def __getattr__(self, name):
        
        object.__getattribute__(self, name)
    
    def set_connections(self, **kwargs):
        """
        Special version of the method for the class Controller.
        
        It raises an error since this method is not meant to be called for this class.
        """
        raise AttributeError("SERCpy: Method 'set_connections' is not available for Controllers.")
    
    

class SolarController( Controller ):
    """
    Controller for a pump that propels
    the heat transfer fluid through a solar field.
    
    The control signal produced
    by this controller can take
    only two values: `0` and `1`.
    When the control signal is equal to `1`,
    the pump operates with its
    rated flowrate; when it is equal to `0`, the
    pump does not operate.
    
    Parameters
    ----------
    min_irradiance : float
        Minimum irradiance value
        (W/m2) with which the pump will
        start operating.
    
    controlled_pump : :doc:`Pump </devices/pump/pump>`, optional
        Pump controlled by the controller.
        The only purpose of providing this
        argument is that the controller
        automatically sets itself as the
        controller of the pump. In other
        words, it establishes a connection 
        between itself and the pump, so
        that the pump takes the signal of the
        controller as control signal when
        being simulated. If this parameter is
        not provided, the same connection
        can be established manually by the user.
    
    security_shutdown : :doc:`ExcessTempShutDown </devices/controller/excesstempshutdown>`, optional
        Controller that shuts down the
        solar energy supply when the system
        reaches excessive temperatures.
        If not provided, the solar field is
        never deactivated because of this.
        
    Attributes updated by the method compute_outputs
    ------------------------------------------------
    control_signal : float
        Value in the range 0 - 1 that represents the control signal
        produced by the controller.
        
    convergence : bool
        Inherited from :doc:`Device </devices/device_class>`.
    
    Methods
    -------
    compute_outputs
        Compute the control signal produced by the controller.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    """
    
    def __init__(self, min_irradiance, controlled_pump = None, security_shutdown = None ):
        
        from .pump import Pump
        
        if controlled_pump is not None:
            if not isinstance(controlled_pump, Pump):
                raise TypeError("SolarController: Argument 'controlled_pump' must be an instance of sercpy.pump.Pump.")
            controlled_pump.set_connections( controller = self )
        
        if security_shutdown is None:
            self._security_shutdown = Controller()
        else:
            if not isinstance(security_shutdown, Controller):
                raise TypeError("SolarController: Argument 'security_shutdown' is expected to be a controller (i.e. an instance of sercpy.controller.Controller).")
            self._security_shutdown = security_shutdown
            
        self._security_control_signal_last = 1
        
        try:
            min_irradiance = float( min_irradiance )
        except:
            raise TypeError("LoadTempController: 'min_irradiance' must be convertible to type 'float'.")
        if not min_irradiance > 0:
            raise ValueError("LoadTempController: Argument 'min_irradiance' must be larger than zero.")
        
        self._min_irradiance = min_irradiance
        self._control_signal = 1
        
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if type( iteration_number ) is not int:
            raise TypeError("SolarController.compute_outputs: Argument 'iteration_number' must be an 'int'.")
        if not iteration_number >= 0:
            raise ValueError("SolarController.compute_outputs: Argument 'iteration_number' must be >= 0.")
        
        if iteration_number == 0:
            convergence = False
            if type( operating_conditions ) is not dict:
                raise TypeError("SolarController.compute_outputs: Argument 'operating_conditions' must be a dictionary.")
            if not 'irradiance_first_row' in operating_conditions:
                raise KeyError("SolarController.compute_outputs: Irradiance data could not be retrieved from 'operating_conditions'. Maybe you forgot to call the method 'MeteoProfile.compute_poa_irradiance'. After this, redefine the instance of `OperatingConditions` for the change to be applied.")
            self._irradiance_last = operating_conditions[ 'irradiance_first_row' ]
        else:
            convergence = True
        
        try:
            security_control_signal = self._security_shutdown._control_signal
        except AttributeError:
            self._convergence = False
            self._control_signal = 1 * ( self._irradiance_last >= self._min_irradiance )
            return
        
        if not security_control_signal in [ 0, 1 ]:
            raise ValueError(f"SolarController: Only 1 or 0 should be received from security shutdown controller. Value received: {security_control_signal}")
        
        self._convergence = convergence and ( security_control_signal == self._security_control_signal_last )
        self._security_control_signal_last = security_control_signal
        
        self._control_signal = 1 * ( self._irradiance_last >= self._min_irradiance ) * ( security_control_signal == 1 )
        
class LoadTempController( Controller ):
    """
    Controller that prevents the thermal
    load flow from reaching excessive temperatures.
    
    This controller is meant to be
    used in systems with the following features:
        
        - It is required to heat a flow that represents the thermal load
          of the heating system.
          
        - That flow is heated through a heat exchanger,
          with thermal energy extracted from a storage tank.
        
        - The load flow has a certain "setpoint" or desired outlet temperature,
          and it is not supposed to surpass that temperature.
          
        - To heat the load flow, a hot flow is extracted from the upper part
          of the tank with a pump; then it passes through the aforementioned
          heat exchanger to heat the load flow, and is re-introduced into the
          lower part of the tank.
          
    The logic of the controller is as follows:
    
    Only when the internal temperature of the storage tank
    is high enough for the load flow to reach a temperature
    higher than its setpoint, the controller reduces the flowrate
    produced by the pump, in order to keep the temperature of the
    load flow around its setpoint as it leaves
    the heat exchanger. This has two benefits:

        - It prevents the load flow from reaching
          temperatures higher than desired, which,
          depending on the process involved,
          could be considerably detrimental.
        
        - It prevents thermal energy from being
          used unnecessarily,
          thus keeping it
          stored inside the tank.
    
    Parameters
    ----------
    heat_exchanger : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`
        Heat exchanger where the flow extracted from the tank gets heated.
    
    min_dT : float
        Minimum temperature change expected for the heated flow (°C).
    
    temp_tolerance : float
        Maximum temperature discrepancy (°C)
        allowed between the expected temperature
        shift and the actual temperature
        shift experimented by the heated flow.
    
    heat_source_controller : :doc:`Controller </devices/controller/controller>`
        Controller that activates and deactivates the heat source. This heat source
        is most likely a solar field that represent the heat source at the other
        side of the heat exchanger therefore, this argument will most likely be
        an instance of
        :doc:`Controller </devices/controller/solarcontroller>`.
    
    controlled_pump : :doc:`Pump </devices/pump/pump>`, optional
        Pump controlled by the controller.
        The only purpose of providing this
        argument is that the controller
        automatically sets itself as the
        controller of the pump. In other
        words, it establishes a connection 
        between itself and the pump, so
        that the pump takes the signal of the
        controller as control signal when
        being simulated. If this parameter is
        not provided, the same connection
        can be established manually by the user.
    
    last_signal_weight : float, optional
        When performing iterations to find the signal value that satisfies the
        condition required, the new signal value is computed as:
            
            `new_signal=last_signal*last_signal_weight+new_signal*(1-last_signal_weight)`
        
        Thus, the parameter `last_signal_weight`, if larger than zero, is a stabilizer
        for the signal values produced by the controller in consecutive iterations.
        Allowed range: `0 <= last_signal_weight <= 0.999`. If not provided, its
        value defaults to `0.0`.
    
    iteration_cycle : list of bool, optional
        This parameter specifies on which iterations of each simulation time step
        the controller will actually update its signal value. If not specified,
        the signal is updated in every iteration. For instance, if the value of
        this parameter is `[0, 0, 1, 0, 1, 0, 0]`, the controller will only update
        its signal in the 3rd and 5th iterations of 7-iteration cycles.
        Changing the controller's signal value in every iteration commonly
        impedes convergence, especially if there is more than one controller
        looking for a solution.
    
    Attributes updated by the method compute_outputs
    ------------------------------------------------
    control_signal : float
        Value in the range 0 - 1 that represents the control signal
        produced by the controller.
        
    convergence : bool
        Inherited from :doc:`Device </devices/device_class>`.
    
    Methods
    -------
    compute_outputs
        Compute the control signal produced by the controller.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria
        of the `LoadTempController` instance inside a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    update_state
        Method to update the internal state of the
        controller when the time step computations are over.
        See :doc:`Device.update_state
        </devices/device_methods/update_state>`
        for more details.
    
    """
    
    # compute_input_convergence
    #     Determine whether the inputs received by the `LoadTempController` instance
    #     in subsequent iterations of a simulation time step have converged.
    #     See :doc:`Device.compute_input_convergence
    #     </devices/device_methods/compute_input_convergence>`
    #     for more details.
    
    def __init__( self, *,
                 
                 controlled_pump,
                 heat_exchanger,
                 tank,
                 turn_on_dT,
                 turn_off_dT,
                 temp_tolerance,
                 last_signal_weight = None,
                 iteration_cycle = None ):
        
        ## Validate arguments
        
        from .pump import Pump
        from .heat_exchanger import HeatExchanger
        from .storage import StorageTank
        
        if not isinstance(controlled_pump, Pump):
            raise TypeError("LoadTempController: Argument 'controlled_pump' must be an instance of sercpy.pump.Pump.")
        if not isinstance(heat_exchanger, HeatExchanger):
            raise TypeError("LoadTempController: Argument 'heat_exchanger' must be an instance of sercpy.pump.HeatExchanger.")
        if not isinstance(tank, StorageTank):
            raise TypeError("LoadTempController: Argument 'tank' must be an instance of sercpy.pump.StorageTank.")
            
        try:
            turn_on_dT = float( turn_on_dT )
        except:
            raise TypeError("LoadTempController: 'turn_on_dT' must be convertible to type 'float'.")
        if not turn_on_dT > 0:
            raise ValueError("LoadTempController: Argument 'turn_on_dT' must be larger than zero.")
            
        try:
            turn_off_dT = float( turn_off_dT )
        except:
            raise TypeError("LoadTempController: 'turn_off_dT' must be convertible to type 'float'.")
        if not turn_off_dT > 0:
            raise ValueError("LoadTempController: Argument 'turn_off_dT' must be larger than zero.")
            
        if not ( turn_on_dT > turn_off_dT ):
            raise ValueError("LoadTempController: Argument 'turn_on_dT' must be larger than 'turn_off_dT'.")
        
        try:
            temp_tolerance = float( temp_tolerance )
        except:
            raise TypeError("LoadTempController: 'temp_tolerance' must be convertible to type 'float'.")
        if not temp_tolerance > 0:
            raise ValueError("LoadTempController: Argument 'temp_tolerance' must be larger than zero.")
            
        if last_signal_weight is not None:
            try:
                last_signal_weight = float( last_signal_weight )
            except:
                raise TypeError("LoadTempController: 'last_signal_weight' must be convertible to type 'float'.")
            if not ( last_signal_weight >= 0 and last_signal_weight <= 0.999 ):
                raise ValueError("LoadTempController: Argument 'last_signal_weight' must be in the range 0 <= last_signal_weight <= 0.999.")
        else:
            last_signal_weight = 0
        
        if iteration_cycle is not None:
            try:
                iteration_cycle = [ value for value in iteration_cycle ]
                assert all([ type( value ) is bool or value in [ 0, 1 ] for value in iteration_cycle ])
            except:
                raise TypeError("LoadTempController: Argument 'iteration_cycle' must be a list of boolean values.")
                
        # Assign attributes
        
        self._control_signal = 1
        self._current_state = 'on'
        self._heat_exchanger = heat_exchanger
        self._tank = tank
        
        self._iteration_cycle = iteration_cycle
        
        self._turn_on_dT = turn_on_dT
        self._turn_off_dT = turn_off_dT
        self._temp_tolerance = temp_tolerance
        self._last_signal_weight = last_signal_weight
        
        self._min_signal = controlled_pump.minimum_flowrate / controlled_pump.rated_flowrate
        if self._min_signal == 0:
            self._min_signal = 1e-4
        controlled_pump.set_connections( controller = self )
        
    def _check_condition( self, demanded_flowrate, HX_load_state_in, HX_load_state_out, set_state, tank_top_temp ):
        
        current_signal = self._control_signal
        
        tank_turnOff_temp = HX_load_state_in.T + self._turn_off_dT
        tank_turnOn_temp = HX_load_state_in.T + self._turn_on_dT
        
        if current_signal == 0 and any( [ 
                
                demanded_flowrate == 0 or tank_top_temp < tank_turnOff_temp ,
                self._current_state == 'off' and tank_top_temp < tank_turnOn_temp ]):
            
            return True
        
        if demanded_flowrate > 0 and any( [ 
                
                current_signal == 1 and HX_load_state_out.h <= set_state.h ,
                current_signal == self._min_signal and HX_load_state_out.h >= set_state.h ,
                abs( HX_load_state_out.T - set_state.T ) <= self._temp_tolerance ] ):
                
            return True
        
        return False
    
    def _update_signal_value( self, demanded_flowrate, HX_load_state_in, HX_load_state_out, set_state, tank_top_temp ):
        
        current_signal = self._control_signal
        
        tank_turnOff_temp = HX_load_state_in.T + self._turn_off_dT
        tank_turnOn_temp = HX_load_state_in.T + self._turn_on_dT
        
        if demanded_flowrate == 0 or tank_top_temp < tank_turnOff_temp:
            self._control_signal = 0
            return
        
        if self._current_state == 'off' and tank_top_temp < tank_turnOn_temp:
            self._control_signal = 0
            return
        
        if current_signal == 0:
            self._control_signal = 1
            return
        
        if current_signal == 1 and HX_load_state_out.h <= set_state.h:
            self._control_signal = 1
            return
        
        if HX_load_state_out.h == HX_load_state_in.h:
            self._control_signal = 1
            return
        
        new_signal = current_signal*( set_state.h - HX_load_state_in.h )/( HX_load_state_out.h - HX_load_state_in.h )
        new_signal = new_signal*( 1 - self._last_signal_weight ) + current_signal*self._last_signal_weight
        new_signal = max( [ min( [ new_signal, 1 ] ), self._min_signal ] )
        self._control_signal = new_signal
    
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if type( iteration_number ) is not int:
            raise TypeError("LoadTempController.compute_outputs: Argument 'iteration_number' must be an 'int'.")
        if not iteration_number >= 0:
            raise ValueError("LoadTempController.compute_outputs: Argument 'iteration_number' must be >= 0.")
        
        if type( operating_conditions ) is not dict:
            raise TypeError("SolarController.compute_outputs: Argument 'operating_conditions' must be a dictionary.")
            
        if not "T_set" in operating_conditions:
            raise KeyError("LoadTempController: 'T_set' (i.e. setpoint temperature) could not be obtained from 'operating_conditions'.")
        
        T_set = operating_conditions[ "T_set" ]
        
        try:
            HX_load_state_in = self._heat_exchanger.inlet_load.state
            HX_load_state_out = self._heat_exchanger.outlet_load.state
            HX_load_flowrate = self._heat_exchanger.outlet_load.flowrate
        except AttributeError:
            self._convergence = False
            return
        
        set_state = HX_load_state_out.fluid.state( T = T_set )
        tank_top_temp = self._tank.top_temp
        
        tank_turnOff_temp = HX_load_state_in.T + self._turn_off_dT
        tank_turnOn_temp = HX_load_state_in.T + self._turn_on_dT
        
        if self._current_state == 'on' and tank_top_temp < tank_turnOff_temp:
            self._new_state = 'off'
        elif self._current_state == 'off' and tank_top_temp > tank_turnOn_temp:
            self._new_state = 'on'
        else:
            self._new_state = self._current_state
        
        if iteration_number == 0:
            self.compute_input_convergence(
                relative_inputs = [ HX_load_flowrate ],
                state_inputs = [ HX_load_state_in, HX_load_state_out ], prior = False )
            self._update_signal_value( HX_load_flowrate, HX_load_state_in, HX_load_state_out, set_state, tank_top_temp )
            return
        else:
            prior = self._check_condition(
                
                HX_load_flowrate,
                HX_load_state_in,
                HX_load_state_out,
                set_state,
                tank_top_temp )
            
            self.compute_input_convergence(
                relative_inputs = [ HX_load_flowrate ],
                state_inputs = [ HX_load_state_in, HX_load_state_out ], prior = prior )
        
        if ( not self._convergence ) and (
                
                self._iteration_cycle is None or self._iteration_cycle[  iteration_number % len( self._iteration_cycle )  ] ):
            
            self._update_signal_value( HX_load_flowrate, HX_load_state_in, HX_load_state_out, set_state, tank_top_temp )
    
    def update_state(self):
        
        self._current_state = self._new_state
        
class ExcessTempShutDown( Controller ):
    """
    Controller that prevents an
    energy storage tank from overheating.
    
    The control signal produced by
    this controller is equal to `1`
    unless the temperature of
    the tank's top node suprasses
    a certain limit. In that case,
    the signal changes to `0` until the
    tank's temperature drops below
    that temperature minus a hysteresis value.
    
    For instance, if the maximum temperature
    allowed for the tank is 100 °C and the hysteresis
    is 5 °C, the signal changes to `0` when the tank
    reaches 100 °C, and it changes to `1` again when the tank's
    temperature drops below 95 °C.
    
    Parameters
    ----------
    tank : :doc:`StorageTank </devices/storage/storagetank_class>`
        Storage tank whose temperature will be monitored.
    
    tank_max_temp : float
        Maximum temperature allowed for the tank (°C).
        Allowed range: `30 <= tank_max_temp <= 250`.
    
    hysteresis : float
        Difference between the temperature at which the controller shuts down
        the system, and the temperature at which the system turns on again.
    
    Attributes updated by the method compute_outputs
    ------------------------------------------------
    control_signal : float
        Value in the range 0 - 1 that represents the control signal
        produced by the controller.
        
    convergence : bool
        Inherited from :doc:`Device </devices/device_class>`.
    
    Methods
    -------
    compute_outputs
        Compute the control signal produced by the controller.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    update_state
        Method to update the internal state of the
        controller when the time step computations are over.
        See :doc:`Device.update_state
        </devices/device_methods/update_state>`
        for more details.
    
    """
    
    def __init__( self, *,
                 
                 tank,
                 tank_max_temp,
                 hysteresis, ):
        
        from .storage import StorageTank
        
        if not isinstance( tank, StorageTank ):
            raise TypeError("ExcessTempShutDown: Argument 'tank' must be an instance of sercpy.storage.StorageTank.")
        
        try:
            tank_max_temp = float( tank_max_temp )
        except:
            raise TypeError("ExcessTempShutDown: Argument 'tank_max_temp' must be convertible to type 'float'.")
        if not ( tank_max_temp >= 30 and tank_max_temp <= 250 ):
            raise ValueError("ExcessTempShutDown: Argument 'tank_max_temp' must be in the range 30°C <= tank_max_temp <= 250°C.")
        
        try:
            hysteresis = float( hysteresis )
        except:
            raise TypeError("ExcessTempShutDown: Argument 'tank_max_temp' must be convertible to type 'float'.")
        if not hysteresis > 0:
            raise ValueError("ExcessTempShutDown: Argument 'hysteresis' must be larger than zero.")
        
        self._control_signal = 1
        self._current_state = 'on'
        self._new_state = 'on'
        self._convergence = False
        
        self._tank = tank
        self._tank_max_temp = tank_max_temp
        self._hysteresis = hysteresis
        
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if type( iteration_number ) is not int:
            raise TypeError("ExcessTempShutDown.compute_outputs: Argument 'iteration_number' is expected to be an 'int'.")
            if not iteration_number >= 0:
                raise ValueError("ExcessTempShutDown.compute_outputs: Argument 'iteration_number' must be >= 0.")
        
        if iteration_number == 0:
            self._convergence = False
            tank_top_temp = self._tank.top_temp
            if tank_top_temp > self._tank_max_temp:
                self._control_signal = 0
                self._new_state = 'off'
            elif tank_top_temp > self._tank_max_temp - self._hysteresis and self._current_state == 'off':
                self._control_signal = 0
                self._new_state = 'off'
            else:
                self._control_signal = 1
                self._new_state = 'on'
        else:
            self._convergence = True
    
    def update_state(self):
        self._current_state = self._new_state

class TankChargeController( Controller ):
    """
    Controller that controls the charging process of a thermal storage tank.
    
    This controller can be used when the system meets a few requirements:
        
        - A storage tank receives thermal energy
          from a solar field through a heat exchanger.
        
        - In order to charge the tank, a
          pump extracts a fluid flow from the lower part
          of the tank and makes it pass through a heat exchanger,
          where it receives energy from the solar field.
        
        - After passing through the heat
          exchanger, the flow is re-introduced
          into the upper part of the tank.
    
    This controller is meant to control the pump that
    propels the flow that is taken from the tank and
    re-introduced after being heated.
    
    The logic of this controller is as follows:
    when the solar field is not producing enough power
    for the heated flow's temperature to
    rise more than a certain minimum value,
    the controller reduces the flowrate produced by the pump,
    thus increasing the temperature shift undergone by the flow.
    When this is done, the flowrate is adjusted
    so that the temperature shift is approximately equal to the
    minimum value set by the user. This prevents stratification
    inside the tank from vanishing because the upper
    part of the tank is receiving
    large amounts of low-temperature fluid.
    
    Parameters
    ----------
    heat_exchanger : :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`
        Heat exchanger where the flow extracted from the tank gets heated.
    
    min_dT : float
        Minimum temperature change expected for the heated flow (°C).
    
    temp_tolerance : float
        Maximum temperature discrepancy (°C)
        allowed between the expected temperature
        shift and the actual temperature
        shift experimented by the heated flow.
    
    heat_source_controller : :doc:`Controller </devices/controller/controller>`
        Controller that activates and deactivates the heat source. This heat source
        is most likely a solar field that represent the heat source at the other
        side of the heat exchanger therefore, this argument will most likely be
        an instance of
        :doc:`Controller </devices/controller/solarcontroller>`.
    
    controlled_pump : :doc:`Pump </devices/pump/pump>`, optional
        Pump controlled by the controller.
        The only purpose of providing this
        argument is that the controller
        automatically sets itself as the
        controller of the pump. In other
        words, it establishes a connection 
        between itself and the pump, so
        that the pump takes the signal of the
        controller as control signal when
        being simulated. If this parameter is
        not provided, the same connection
        can be established manually by the user.
    
    last_signal_weight : float, optional
        When performing iterations to find the signal value that satisfies the
        condition required, the new signal value is computed as:
            
            `new_signal=last_signal*last_signal_weight+new_signal*(1-last_signal_weight)`
        
        Thus, the parameter `last_signal_weight`, if larger than zero, is a stabilizer
        for the signal values produced by the controller in consecutive iterations.
        Allowed range: `0 <= last_signal_weight <= 0.999`. If not provided, its
        value defaults to `0.0`.
    
    iteration_cycle : list of bool, optional
        This parameter specifies on which iterations of each simulation time step
        the controller will actually update its signal value. If not specified,
        the signal is updated in every iteration. For instance, if the value of
        this parameter is `[0, 0, 1, 0, 1, 0, 0]`, the controller will only update
        its signal in the 3rd and 5th iterations of 7-iteration cycles.
        Changing the controller's signal value in every iteration commonly
        impedes convergence, especially if there is more than one controller
        looking for a solution.
    
    Attributes updated by the method compute_outputs
    ------------------------------------------------
    control_signal : float
        Value in the range 0 - 1 that represents the control signal
        produced by the controller.
        
    convergence : bool
        Inherited from :doc:`Device </devices/device_class>`.
    
    Methods
    -------
    compute_outputs
        Compute the control signal produced by the controller.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria
        of the `TankChargeController` instance inside a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    """
    
    # compute_input_convergence
    #     Determine whether the inputs received by the `TankChargeController`
    #     instance in subsequent iterations of a simulation
    #     time step have converged. See :doc:`Device.compute_input_convergence
    #     </devices/device_methods/compute_input_convergence>`
    #     for more details.
    
    def __init__( self, *,
                 
                  heat_exchanger,
                  min_dT,
                  temp_tolerance,
                  heat_source_controller,
                  controlled_pump = None,
                  last_signal_weight = None,
                  iteration_cycle = None ):
        
        ## Validate arguments
        
        from .pump import Pump
        from .heat_exchanger import HeatExchanger
        
        if not isinstance(controlled_pump, Pump):
            raise TypeError("TankChargeController: Argument 'controlled_pump' must be an instance of sercpy.pump.Pump.")
        if not isinstance(heat_exchanger, HeatExchanger):
            raise TypeError("TankChargeController: Argument 'heat_exchanger' must be an instance of sercpy.pump.HeatExchanger.")
        if not isinstance(heat_source_controller, Controller):
            raise TypeError("TankChargeController: Argument 'heat_source_controller' must be an instance of sercpy.pump.Controller.")
        
        try:
            min_dT = float( min_dT )
        except:
            raise TypeError("TankChargeController: 'min_dT' must be convertible to type 'float'.")
        if not min_dT > 0:
            raise ValueError("TankChargeController: Argument 'min_dT' must be larger than zero.")
        
        try:
            temp_tolerance = float( temp_tolerance )
        except:
            raise TypeError("TankChargeController: 'temp_tolerance' must be convertible to type 'float'.")
        if not temp_tolerance > 0:
            raise ValueError("TankChargeController: Argument 'temp_tolerance' must be larger than zero.")
        
        if last_signal_weight is not None:
            try:
                last_signal_weight = float( last_signal_weight )
            except:
                raise TypeError("TankChargeController: 'last_signal_weight' must be convertible to type 'float'.")
            if not ( last_signal_weight >= 0 and last_signal_weight <= 0.999 ):
                raise ValueError("TankChargeController: Argument 'last_signal_weight' must be in the range 0 <= last_signal_weight <= 0.999.")
        else:
            last_signal_weight = 0
        
        if iteration_cycle is not None:
            try:
                iteration_cycle = [ value for value in iteration_cycle ]
                assert all([ type( value ) is bool or value in [ 0, 1 ] for value in iteration_cycle ])
            except:
                raise TypeError("LoadTempController: Argument 'iteration_cycle' must be a list of boolean values.")
        
        ## Assign attributes
        
        self._control_signal = 1
        self._heat_exchanger = heat_exchanger
        self._heat_source_controller = heat_source_controller
        
        self._iteration_cycle = iteration_cycle
        
        self._last_signal_weight = last_signal_weight
        
        self._min_dT = min_dT
        self._temp_tolerance = temp_tolerance
        
        self._min_signal = controlled_pump.minimum_flowrate / controlled_pump.rated_flowrate
        if self._min_signal == 0:
            self._min_signal = 1e-4
        controlled_pump.set_connections( controller = self )
    
    def _check_condition( self, heat_source_control_signal, HX_load_state_in, HX_load_state_out ):
        
        current_signal = self._control_signal
        
        if current_signal == 0 and heat_source_control_signal == 0:
            return True
        
        desired_state_out = HX_load_state_in.fluid.state( T = HX_load_state_in.T + self._min_dT )
        
        if current_signal == 1 and HX_load_state_out.h >= desired_state_out.h:
            return True
        
        if current_signal == self._min_signal and HX_load_state_out.h <= desired_state_out.h:
            return True
        
        if abs( HX_load_state_out.T - desired_state_out.T ) < self._temp_tolerance:
            return True
        
        return False
    
    def _update_signal_value( self, heat_source_control_signal, HX_load_state_in, HX_load_state_out ):
        
        if heat_source_control_signal == 0:
            self._control_signal = 0
            return
        
        current_signal = self._control_signal
        
        if current_signal == 0:
            self._control_signal = 1
            return
        
        desired_state_out = HX_load_state_in.fluid.state( T = HX_load_state_in.T + self._min_dT )
        
        if current_signal == 1 and HX_load_state_out.h >= desired_state_out.h:
            self._control_signal = 1
            return
        
        if current_signal == self._min_signal and HX_load_state_out.h <= desired_state_out.h:
            self._control_signal = self._min_signal
            return
        
        new_signal = current_signal*( HX_load_state_out.h - HX_load_state_in.h )/( desired_state_out.h - HX_load_state_in.h )
        new_signal = new_signal*( 1 - self._last_signal_weight ) + current_signal*self._last_signal_weight
        new_signal = max( [ min( [ new_signal, 1 ] ), self._min_signal ] )
        self._control_signal = new_signal
    
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if type( iteration_number ) is not int:
            raise TypeError("LoadTempController.compute_outputs: Argument 'iteration_number' must be an 'int'.")
        if not iteration_number >= 0:
            raise ValueError("LoadTempController.compute_outputs: Argument 'iteration_number' must be >= 0.")
        
        try:
            HX_load_state_in = self._heat_exchanger.inlet_load.state
            HX_load_state_out = self._heat_exchanger.outlet_load.state
            HX_load_flowrate = self._heat_exchanger.outlet_load.flowrate
            heat_source_control_signal = self._heat_source_controller.control_signal
        except AttributeError:
            self._convergence = False
            return
        
        if iteration_number == 0:
            self.compute_input_convergence(
                relative_inputs = [ heat_source_control_signal, HX_load_flowrate ],
                state_inputs = [ HX_load_state_in, HX_load_state_out ], prior = False )
            self._update_signal_value( heat_source_control_signal, HX_load_state_in, HX_load_state_out )
            return
        else:
            prior = self._check_condition(
                
                heat_source_control_signal,
                HX_load_state_in,
                HX_load_state_out )
            
            self.compute_input_convergence(
                relative_inputs = [ heat_source_control_signal, HX_load_flowrate ],
                state_inputs = [ HX_load_state_in, HX_load_state_out ], prior = prior )
        
        if ( not self._convergence ) and (
                
                self._iteration_cycle is None or self._iteration_cycle[  iteration_number % len( self._iteration_cycle )  ] ):
            
            self._update_signal_value( heat_source_control_signal, HX_load_state_in, HX_load_state_out )