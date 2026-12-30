# -*- coding: utf-8 -*-
"""
Created on Wed Oct 14 09:46:22 2026

@author: Adrian Riebel Brummer
"""

from ..fluids import FluidState

class Outlet:
    """
    Model for a flow outlet of a device.
    
    Instances of this class are meant to be attributes
    of the devices that make up a thermal system, i.e., instances
    of the class :doc:`Device </devices/device_class>`.
    
    This very simple class has two concrete goals:
        
        1. Storing the features of the flow that is leaving a device.
           These features are: its thermodynamic state and its flowrate.
           This is done by assigning the attributes discussed below,
           and should be done as part of the tasks carried out by
           the :doc:`method compute_outputs 
           </devices/device_methods/compute_outputs>`
           of the device to which
           the `Outlet` instance belongs.
        2. Passing the aforementioned information
           to the device that receives the flow.
           In order to achieve this behavior, a connection between the
           devices must be established with the method
           :doc:`Device.set_connections
           </devices/device_methods/set_connections>`.
    
    Attributes
    ----------
    state : :doc:`FluidState </fluids/fluidstate_class>`
        Object that defines the thermodynamic state of the fluid that is
        passing through the outlet.
    
    flowrate : float
        Flowrate passing through the outlet (kg/s).
    
    """
    
    @property
    def state(self):
        """
        Instance of sercpy.fluids.Fluid that stores the thermodynamic
        properties of the fluid passing through the outlet.
        """
        if not hasattr( self, "_state" ):
            raise AttributeError("Outlet: Attribute 'state' has not been defined.")
        return self._state
    
    @state.setter
    def state( self, state ):
        """
        Instance of sercpy.fluids.Fluid that stores the thermodynamic
        properties of the fluid passing through the outlet.
        """
        if not isinstance(state, FluidState):
            raise TypeError("Outlet: state must be an instance of sercpy.fluids.FluidState.")
        self._state = state
    
    @property
    def flowrate(self):
        """
        Flowrate passing through the outlet (kg/s).
        """
        if not hasattr( self, "_flowrate" ):
            raise AttributeError("Outlet: Attribute 'flowrate' has not been defined.")
        return self._flowrate
    
    @flowrate.setter
    def flowrate(self, flowrate):
        """
        Flowrate passing through the outlet (kg/s).
        """
        if flowrate is None:
            self._flowrate = None
            return
        try:
            flowrate = float(flowrate)
        except:
            raise TypeError("Outlet: flowrate must be a numeric value.")
        if flowrate < 0:
            raise ValueError(f"Outlet: Flowrate cannot be negative. Flowrate value introduced: {flowrate}")
        self._flowrate = flowrate
        
    @property
    def T(self):
        """
        Temperature of the fluid passing through the outlet (°C).
        """
        if not hasattr( self, "_state" ):
            raise AttributeError("Outlet: Attribute 'state' has not been defined.")
        return self._state.T
    
    @property
    def temp(self):
        """
        Temperature of the fluid passing through the outlet (°C).
        """
        return self.T
    
    @property
    def h(self):
        """
        Specific enthalpy of the fluid passing through the outlet (J/kg).
        """
        if not hasattr( self, "_state" ):
            raise AttributeError("Outlet: Attribute 'state' has not been defined.")
        return self._state.h

class Device:
    """
    Base class for the objects that model
    the individual components of a thermal system.
    
    This class is not meant to be used as-is,
    but to develop derived classes.
    
    The default initializing function takes no parameters,
    sets the attribute `convergence` to `True`,
    and assigns an :ref:`Outlet <class_outlet>`
    instance which is accessible with
    the attribute name `outlet`.
    
    The method `compute_outputs`, which
    is the most relevant for devices in **SERCpy**,
    is empty in this base class, and
    should be overriden in derived classes.
    
    Attributes
    ----------
    outlet : :ref:`Outlet <class_outlet>`
        The base `Device` class has
        an outlet by default, which can be used to
        store the device's outputs
        and pass them to other devices. More outlets
        can be assigned in derived classes,
        and all of them must
        have names that begin with `outlet`.
    
    inlet_1, inlet_2, ... : :ref:`Outlet <class_outlet>`
        Outlets of other devices
        from which the `Device` instance
        extracts its inputs. These
        attributes must be assigned through the
        method :doc:`Device.set_connections
        </devices/device_methods/set_connections>`.
    
    controller : :doc:`Controller </devices/controller/controller>`
        :doc:`Controller </devices/controller/controller>` instance
        that controls the device's operation.
        Not all devices must have a controller.
        This attribute must be assigned through the
        method :doc:`Device.set_connections
        </devices/device_methods/set_connections>`.
    
    convergence_criteria_defined : bool
        Boolean value stating whether the
        convergence criteria of the device
        have already been set through the method
        :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
    
    Attributes updated by compute_outputs
    -------------------------------------
    convergence : bool
        This boolean value should become
        `True` when the device-type object
        is in the right conditions to stop
        the iterations for the current time step.
        For most devices, this implies that the input
        values received by the `Device` instance,
        which are then used as parameters
        to compute the outputs, are
        similar enough in subsequent iterations,
        so that no further iterations are needed
        (see the method :doc:`Device.compute_input_convergence
        </devices/device_methods/compute_input_convergence>`,
        which is the built-in method of the class `Device`
        to compute the attribute `convergence`).
        Some devices, however, such as :doc:`pumps </devices/pump/pump>`
        and :doc:`controllers </devices/controller/controller>`,
        require additional conditions to be satisfied.
    
    Methods
    -------
    :doc:`compute_outputs </devices/device_methods/compute_outputs>`
        Empty method that should be overriden in any functional derived class.
    
    :doc:`set_connections </devices/device_methods/set_connections>`
        Set the connections with other devices of the thermal system.
    
    :doc:`set_convergence_criteria </devices/device_methods/set_convergence_criteria>`
        Establish the convergence criteria of the `Device` instance inside a simulation.
    
    :doc:`compute_input_convergence </devices/device_methods/compute_input_convergence>`
        Determine whether the inputs received by the `Device` instance
        in subsequent iterations of a simulation time step have converged.
        
    :doc:`update_state </devices/device_methods/update_state>`
        Method to update the internal state of a
        device when the time step computations are over.
    
    """
    
    def __init__(self):
        
        self._convergence = True
        self.outlet = Outlet()
        self._convergence_criteria_defined = False
    
    @property
    def convergence(self):
        """
        Boolean value stating whether the device is in the right conditions to
        terminate the iterations of the current time step, in the context of a
        simulation.
        """
        if not hasattr( self, "_convergence" ):
            class_name = self.__class__.__name__
            raise AttributeError(f"{ class_name }: Attribute 'convergence' has not been defined.")
        return self._convergence
    
    @convergence.setter
    def convergence(self, value):
        """
        Boolean value stating whether the device is in the right conditions to
        terminate the iterations of the current time step, in the context of a
        simulation.
        """
        if not ( type( value ) is bool or value in [ 0, 1 ] ):
            class_name = self.__class__.__name__
            raise TypeError(f"{class_name}: Attribute 'convergence' must be a boolean value (True or False).")
        self._convergence = bool( value )
    
    @property
    def convergence_criteria_defined(self):
        if ( not hasattr( self, "_convergence_criteria_defined" ) ) or self._convergence_criteria_defined is False:
            return False
        return True
    
    def set_convergence_criteria( self, *,
                                  relative_tolerance,
                                  temp_tolerance = None,
                                  h_tolerance = None,
                                  temp_normalization_range = None,
                                  h_normalization_range = None ):
        """
        Establish the convergence criteria of the
        `Device` instance inside a simulation.
        
        When used in the context of a simulation, a `Device`
        instance determines that "input convergence"
        has been achieved when the inputs received by it in
        consecutive iterations of the same time
        step differ in less that a certain margin.
        The aforementioned "margin" or "tolerance" is set by this method.
        When covergence is achieved for all components of a simulation,
        the results are recorded for the current time step
        and the simulation proceeds to the next time step.
        
        The argument `relative_tolerance` is the relative discrepancy allowed
        between any type of input (flowrate, control signal, etc.)
        **but** temperature and specific enthalpy.
        
        For temperature and specific enthalpy, convergence is not evaluated
        in terms of relative differences but in terms of **absolute**
        differences (°C for temperature, J/kg for specific enthalpy).
        Moreover, it is only mandatory to set a tolerance for **one**
        of these two quantities
        (it is allowed to specify both of them as well).
        
        There are two ways of setting the tolerances
        for temperature and specific enthalpy:
            
            - By directly setting their values
              (e.g. 0.01 °C for temperature, 50 J/kg for enthalpy).
            - By setting a "normalization range". The absolute
              tolerance is then determined with the result
              `relative_tolerance * normalization_range`.
              For instance, if the value of `relative_tolerance` has been
              set to `1e-3`, and the normalization range for temperature
              is set to `30` (°C) (which may be the difference between
              the maximum and minimum temperatures at which the system
              operates), then the absolute tolerance for temperature
              would be `0.03` (°C). A normalization range may also be
              specified as a pair (i.e. a tuple or list of two numbers).
              In that case, the two numbers are interpreted
              as the minimum and maximum value of the range,
              and therefore the difference between them is used.
        
        **Only the first parameter is always needed.
        At least one of the four latter parameters is needed.
        See the method's descritpion above for more details.**
        
        Parameters
        ----------
        relative_tolerance : float
            Maximum relative difference allowed for all input types except
            temperature and specific enthalpy. Valid range: `1e-8` to `5e-2`.
        
        temp_tolerance : float, optional
            Absolute temperature difference allowed (°C).
            Valid range: `1e-5` to `2`.
        
        h_tolerance : float, optional
            Absolute enthalpy difference allowed (J/kg).
            Valid range: `1e-2` to `10000`.
        
        temp_normalization_range : float or pair, optional
            Normalization range for temperature.
            See the description above for more details.
        
        h_normalization_range : float or pair, optional
            Normalization range for specific enthalpy.
            See the description above for more details.
        
        Returns
        -------
        None.
        
        """
        
        class_name = self.__class__.__name__
        
        try:
            relative_tolerance = float( relative_tolerance )
        except:
            raise TypeError( f"{ class_name }.set_convergence_criteria: 'relative_tolerance' must be convertible to type 'float'." )
            
        if not ( relative_tolerance >= 1e-8 and relative_tolerance <= 5e-2 ):
            raise ValueError( f"{ class_name }.set_convergence_criteria: Argument 'relative_tolerance' must be in the range 1e-8 <= relative_tolerance <= 5e-2." )
        
        self._relative_tolerance = relative_tolerance
        
        if all([ variable is None for variable in [ temp_tolerance, temp_normalization_range, h_tolerance, h_normalization_range ] ]):
            raise ValueError( f"{ class_name }.set_convergence_criteria: At least one of the following arguments must be provided: 'temp_tolerance', 'temp_normalization_range', 'h_tolerance', 'h_normalization_range'.")
        
        elif temp_tolerance is not None and temp_normalization_range is not None:
            raise ValueError( f"{ class_name }.set_convergence_criteria: Arguments 'temp_tolerance' and 'temp_normalization_range' cannot be provided together.")
        
        elif h_tolerance is not None and h_normalization_range is not None:
            raise ValueError( f"{ class_name }.set_convergence_criteria: Arguments 'h_tolerance' and 'h_normalization_range' cannot be provided together.")
            
        if temp_tolerance is not None:
            try:
                temp_tolerance = float( temp_tolerance )
            except:
                raise TypeError( f"{ class_name }.set_convergence_criteria: 'temp_tolerance' must be convertible to type 'float'.")
            self._temp_tolerance = temp_tolerance
            
        elif temp_normalization_range is not None:
            try:
                temp_normalization_range = float( temp_normalization_range )
            except TypeError:
                try:
                    temp_normalization_range = list( temp_normalization_range )
                except:
                    raise TypeError( f"{ class_name }.set_convergence_criteria: 'temp_normalization_range' must be a number or a pair of two different numbers.")
                if not len( temp_normalization_range ) == 2:
                    raise TypeError( f"{ class_name }.set_convergence_criteria: 'temp_normalization_range' must be a number or a pair of two different numbers.")
                try:
                    temp_normalization_range = float( max( temp_normalization_range ) - min( temp_normalization_range ) )
                except:
                    raise TypeError( f"{ class_name }.set_convergence_criteria: 'temp_normalization_range' must be a number or a pair of two different numbers.")
            if temp_normalization_range <= 0:
                raise ValueError( f"{ class_name }.set_convergence_criteria: 'temp_normalization_range' must be larger than zero.")
            
            self._temp_tolerance = relative_tolerance*temp_normalization_range
        
        else:
            self._temp_tolerance = None
        
        if h_tolerance is not None:
            try:
                h_tolerance = float( h_tolerance )
            except:
                raise TypeError( f"{ class_name }.set_convergence_criteria: 'h_tolerance' must be convertible to type 'float'.")
            self._h_tolerance = h_tolerance
        elif h_normalization_range is not None:
            try:
                h_normalization_range = float( h_normalization_range )
            except TypeError:
                try:
                    h_normalization_range = list( h_normalization_range )
                except:
                    raise TypeError( f"{ class_name }.set_convergence_criteria: 'h_normalization_range' must be a number or a pair of two different numbers.")
                if not len( h_normalization_range ) == 2:
                    raise TypeError( f"{ class_name }.set_convergence_criteria: 'h_normalization_range' must be a number or a pair of two different numbers.")
                try:
                    h_normalization_range = float( max( h_normalization_range ) - min( h_normalization_range ) )
                except:
                    raise TypeError( f"{ class_name }.set_convergence_criteria: 'h_normalization_range' must be a number or a pair of two different numbers.")
            if h_normalization_range <= 0:
                raise ValueError( f"{ class_name }.set_convergence_criteria: 'h_normalization_range' must be larger than zero.")
            
            self._h_tolerance = relative_tolerance*h_normalization_range
        
        else:
            self._h_tolerance = None
        
        if self._temp_tolerance is not None and not ( self._temp_tolerance >= 1e-5 and self._temp_tolerance <= 2 ):
            raise ValueError( f"{ class_name }.set_convergence_criteria: 'temp_tolerance' value ( equal to {self._temp_tolerance} ) is out of the allowed range: 1e-5 to 1.")
        
        if self._h_tolerance is not None and not ( self._h_tolerance >= 1e-2 and self._h_tolerance <= 10000 ):
            raise ValueError( f"{ class_name }.set_convergence_criteria: 'h_tolerance' value ( equal to {self._h_tolerance} ) is out of the allowed range: 1e-2 to 5000.")
        
        self._convergence_criteria_defined = True

    def compute_input_convergence( self, *, relative_inputs = None, state_inputs = None, prior = True ):
        """
        Determine whether the inputs received by the `Device` instance
        in subsequent iterations of a simulation time step have converged.
        
        Unless overtly avoided by setting the parameter `prior` to `False`,
        this method computes the attribute `convergence` of the
        :doc:`Device </devices/device_class>` instance.
        
        This method is meant to be called by the method
        :doc:`compute_outputs </devices/device_methods/compute_outputs>`,
        which, as stated in the method's documentation, should be
        implemented in any :doc:`Device </devices/device_class>`-derived class.
        
        The tasks carried out by this method are:
            
            - Comparing the current inputs of the device with the inputs
              received in the previous iteration.
            
            - Determining whether the variation of the inputs from one
              iteration to the next one is small enough to meet the
              convergence criteria of the device. These
              **convergence criteria** should have been set previously
              with the method :doc:`Device.set_convergence_criteria
              </devices/device_methods/set_convergence_criteria>`.
            
            - If convergence is **not** achieved (i.e., the inputs have varied
              more than the allowed margin), then the "last inputs", which will
              be compared with the inputs received in the next iterations,
              are updated to the current input values.
        
        The parameter `prior` is an a-priori value for convergence.
        If convergence has not been achieved for reasons external to the
        calculations carried out by this method (for instance, a pump is
        receiving a flowrate different from the one it is producing),
        then this parameter should be set to `False`. In that case, the
        computation of convergence is skipped since it has already been
        established that convergence was not achieved. **What is the
        purpose of calling this method in this situation, then?** The purpose
        is to update the "last inputs" of the device, as discussed above.
        
        By default, this method compares the inputs recevied from the objects
        explicitly defined as "connections" with the method
        :doc:`Device.set_connections </devices/device_methods/set_connections>`.
        This includes flowrates and thermodynamic states stored by
        :ref:`Outlet <class_outlet>` instances, and control signals produced
        by a :doc:`Controller </devices/controller/controller>`.
        
        If additional "inputs", besides the ones that are obtained from the
        "connections" just mentioned, have to be considered by this method when
        computing the input convergence, they can be specified through
        the parameters `relative_inputs` and `state_inputs` (see below).
        
        Parameters
        ----------
        relative_inputs : list of float, optional
            List of **extra** relative inputs, i.e., the ones that are not
            obtained automatically from the "connections" of the device (see
            the description above). The term "relative" implies that
            inputs that correspond to **temperature-** and **specific enthalpy**
            values should **not** be included in this list. Instead, they should
            be provided through the parameter `state_inputs`.
        
        state_inputs : list of :doc:`FluidState </fluids/fluidstate_class>`, optional
            List of **extra** fluid-state inputs, i.e., the ones that are not
            obtained automatically from the "connections" of the device (see
            the description above).
        
        prior : bool, optional
            When this parameter is `False`, convergence is assumed as `False`
            a-priori. Therefore, it is not computed. If not provided,
            it defaults to `True`.
        
        Returns
        -------
        None.
        
        """
        class_name = self.__class__.__name__
        from .controller import Controller
        
        if not hasattr( self, "_relative_tolerance" ):
            raise AttributeError(f"{ class_name }.compute_input_convergence: Convergence criteria have not been set yet. Use the method { class_name }.set_convergence_criteria.")
        
        if relative_inputs is None:
            relative_inputs = []
        else:
            if type( relative_inputs ) is not list:
                try:
                    relative_inputs = float( relative_inputs )
                    relative_inputs = [ relative_inputs ]
                except:
                    raise TypeError(f"{class_name}.compute_input_convergence: Argument 'relative_inputs' must be a list of numbers or a single number.")
        
        if state_inputs is None:
            state_inputs = []
        else:
            if type( state_inputs ) is not list:
                if not isinstance( state_inputs, FluidState ):
                    raise TypeError(f"{class_name}.compute_input_convergence: Argument 'state_inputs' must be a list of FluidState instances or a single FluidState instance.")
                state_inputs = [ state_inputs ]
        
        if hasattr( self, "_connections_dict" ):
            try:
                for name in self._connections_dict:
                    if isinstance( self._connections_dict[ name ], Outlet ):
                        relative_inputs.append( self._connections_dict[ name ].flowrate )
                        state_inputs.append( self._connections_dict[ name ].state )
                    if isinstance( self._connections_dict[ name ], Controller ):
                        relative_inputs.append( self._connections_dict[ name ].control_signal )
            except:
                self._convergence = False
                return
        
        if not prior:
            self._relative_inputs_last, self._state_inputs_last = relative_inputs, state_inputs
            self._convergence = False
            return
        
        if len( relative_inputs ) == 0 and len( state_inputs ) == 0:
            self._convergence = True
            return
        elif not hasattr( self, "_relative_inputs_last" ):
            self._relative_inputs_last, self._state_inputs_last = relative_inputs, state_inputs
            self._convergence = False
            return
        
        convergence = True
        for i in range( len( relative_inputs ) ):
            current_input = relative_inputs[ i ]
            last_input = self._relative_inputs_last[ i ]
            
            if current_input == 0 or last_input == 0:
                convergence = convergence and current_input == last_input
            elif current_input != last_input:
                convergence = convergence and abs( current_input - last_input ) / min( [ current_input  , last_input ] ) <= self._relative_tolerance
        
        if self._temp_tolerance is not None:
            for i in range( len( state_inputs ) ):
                convergence = convergence and abs( state_inputs[ i ].T - self._state_inputs_last[ i ].T ) <= self._temp_tolerance
        
        if self._h_tolerance is not None:
            for i in range( len( state_inputs ) ):
                convergence = convergence and abs( state_inputs[ i ].h - self._state_inputs_last[ i ].h ) <= self._h_tolerance
        
        self._convergence = convergence
        
        if not self._convergence:
            self._relative_inputs_last, self._state_inputs_last = relative_inputs, state_inputs
            
    def __setattr__(self, name, value):
        """
        Custom method to set the attributes of the `Device` instance.
        
        It handles the following special cases:
            
            - If the attribute's name starts with 'inlet' or es equal to 'controller',
              it throws an error since inlets and the controller must be set through the method
              'Device.set_connections'.
            
            - If the attribute's name starts with 'outlet', it puts an underscore before
              the name of the attribute that is actually assigned.
        
        Returns
        -------
        None.
        
        """
        
        class_name = self.__class__.__name__
        
        if name.startswith( "inlet" ):
            raise TypeError(f"{class_name}: Attributes whose names start with 'inlet' must be specified with the method '{class_name}.set_connections'.")
        elif name == 'controller':
            raise TypeError(f"{class_name}: 'controller' is a reserved attribute name. This attribute must be specified with the method '{class_name}.set_connections'.")
        
        if isinstance( value, Outlet ) and not name.startswith( "outlet" ):
            raise TypeError(f"{class_name}: Outlet instances assigned as attributes must have names starting with 'outlet'.")
        
        if name.startswith( "outlet" ):
            if hasattr( self, "_" + name ):
                raise TypeError(f"{class_name}: Attributes whose names start with 'outlet' are special attributes that can not be re-defined.")
            elif not isinstance( value, Outlet ):
                raise TypeError(f"{class_name}: Attributes whose names start with 'outlet' must be instances of sercpy.devices.Outlet.")
            name = "_" + name
        
        super().__setattr__(name, value)
        
    def __getattr__(self, name):
        """
        Custom method that returns the following attributes:
            
            - Inlets, which are set through the method 'Device.set_connections'
            - Controller, which is set through the method 'Device.set_connections'
            - Outlets
        
        """
        
        class_name = self.__class__.__name__
        
        if name.startswith( "inlet" ) or name == 'controller':
            if hasattr( self, "_" + name ):
                return getattr( self, "_" + name )
            raise AttributeError(f"{class_name}: Attribute '{name}' has not been defined. This attribute should be specified with {class_name}.set_connections.")
        
        if name.startswith( "outlet" ):
            if hasattr( self, "_" + name ):
                return getattr( self, "_" + name )
            raise AttributeError(f"'{class_name}' instance does not have an outlet called '{name}'")
        
        raise AttributeError(f"'{class_name}' object has no attribute '{name}'")
    
    def set_connections( self, **kwargs ):
        """
        Set the connections with other devices of the thermal system.
        
        This documentation is valid for all classes derived from
        :doc:`Device </devices/device_class>`,
        except for :doc:`Controller
        </devices/controller/controller>`. For this class, this method
        is not available.
        
        In general, it can be assumed that the devices in a thermal system:
            
            1. Receive one or more fluid flows
               coming from other devices of the system.
            2. May receive a control signal from a controller.
        
        This method allows the user to establish the devices of a thermal system
        from which the `Device` instance receives the inputs listed above.
        
        The argument types expected by this method are:
            
            :ref:`Outlet <class_outlet>`
                This class provides the features of a fluid flow that is
                leaving another device (flowrate and thermodynamic state),
                and, supposedly, enters the device for which this
                method is called.
            
            :doc:`Controller </devices/controller/controller>`
                Controller that produces the control signal for the device.
        
        The objects provided as arguments to this method can then be retrieved
        as attributes of the `Device` instance, with the same names as the
        keywords provided to this method.
        
        Parameters
        ----------
        **kwargs : :ref:`Outlet <class_outlet>` or :doc:`Controller </devices/controller/controller>`
            Objects from which the device
            will extract the inputs that it uses
            to compute its outputs during
            a simulation, as described above.
            A few general rules on
            the arguments' names are the following:
            
                - :ref:`Outlet <class_outlet>` instances should
                  always have argument names beginning with `inlet`.
                  In general, devices can have several inlets;
                  therefore, any suffix is allowed after the aforementioned
                  prefix. However, each individual device
                  (i.e. classes derived from `Device`) may
                  set its own restrictions; for instance,
                  :doc:`heat exchangers
                  </devices/heat_exchanger/heat_exchanger_class>`
                  only expect the keyword arguments
                  `inlet_source` and `inlet_load` for this method.
                  
                - :doc:`Controller </devices/controller/controller>`
                  instances should always
                  be specified through the keyword argument
                  `controller`, without
                  any prefix or suffix. At most one controller is
                  allowed for each device.
        
        Raises
        ------
        TypeError
            If an unexpected argument name or argument type is received.

        Returns
        -------
        None.

        """
        
        from .controller import Controller
        class_name = self.__class__.__name__
        
        for name in kwargs:
            
            if kwargs[ name ] is None:
                continue
            
            if name.startswith( "inlet" ):
                if not ( kwargs[ name ] is None or isinstance( kwargs[ name ], Outlet ) ):
                    raise TypeError(f"{class_name}.set_connections: Keyword arguments starting with 'inlet' are expected to be instances of sercpy.devices.Outlet.")
            elif name == "controller":
                if not ( kwargs[ name ] is None or isinstance( kwargs[ name ], Controller ) ):
                    raise TypeError(f"{class_name}.set_connections: Keyword argument 'controller' is expected to be an instance of sercpy.devices.Controller.")
            else:
                raise TypeError(f"{class_name}.set_connections: Keyword arguments are expected to be 'controller' or to begin with 'inlet'.")
                
            if hasattr( self, "_connections_dict" ):
                self._connections_dict[ name ] = kwargs[ name ]
            else:
                self._connections_dict = { name: kwargs[ name ] }
            
            attr_name = "_" + name
        
            super().__setattr__(attr_name, kwargs[ name ])
    
    def compute_outputs( self, operating_conditions, iteration_number ):
        """
        Empty method that should be
        overriden in any functional derived class.
        
        It is the method that is called during a
        simulation to compute the outputs that are passed
        to other devices in order to
        simulate the device operating as part of a
        thermal system.
        
        **The two parameters described below should be valid as
        positional arguments in overriding versions of
        this method developed for derived classes.**

        Parameters
        ----------
        operating_conditions : dict
            Dictionary returned by an
            :doc:`OperatingConditions
            </operating_conditions/operating_conditions>`
            instance when the method
            :doc:`OperatingConditions.get_conditions
            </operating_conditions/operating_conditions_methods/get_conditions>`
            is called. This parameter
            defines the external conditions
            under which the system is operating, such
            as the environmental temperature,
            solar irradiance, and demanded flowrate.
        
        iteration_number : int
            Integer that represents the
            number of the iteration within the current time step.
            The first iteration must have the number `0`.
        
        Returns
        -------
        None.
        
        Example
        -------
        The following code shows the structure
        of the method `coumpute_outputs` in a
        class derived from `Device`.
        
        .. code-block:: python
            
            from sercpy.devices import Device
            
            class MyCustomDevice( Device ):
                
                ## The default __init__ method of the class 'Device'
                ## defines the attribute 'outlet' (instance of sercpy.devices.Outlet)
                
                # Method 'compute_outputs'
                def compute_outputs( self, operating_conditions, iteration_number ):
                    
                    # Attribute 'inlet' must have been set previously with 'Device.set_connections'
                    if not hasattr( self, "inlet" ):
                        raise AttributeError("MyCustomDevice: Attribute 'inlet' has not been defined yet.")
                    
                    # If the inputs of the device have not been defined yet,
                    # convergence is set to False and outputs are not computed
                    try:
                        inlet_flowrate = self.inlet.flowrate
                        inlet_state = self.inlet.state
                    except AttributeError:
                        self.convergence = False
                        return
                    
                    # Only if iteration_number > 0 convergence is computed
                    # See Device.compute_input_convergence
                    if iteration_number == 0:
                        self.compute_input_convergence( prior = False )
                    else:
                        self.compute_input_convergence()
                        # If convergence has been achieved, OUTPUTS ARE NOT RE-COMPUTED
                        if self.convergence:
                            return
                    
                    # Output results are computed
                    # _compute_outlet_state is not an actual method of the Device class
                    outlet_state, power = self._compute_outlet_state( inlet_flowrate, inlet_state )
                    
                    # outputs are set
                    self.outlet.state = outlet_state
                    self.outlet.flowrate = inlet_flowrate
                    self.power = power

        """
        return
    
    def update_state(self):
        """
        Method to update the internal state of a device when the time step
        computations are over.
        
        This method, which is empty in the base class :doc:`Device
        </devices/device_class>`, should only be overriden
        if the device being developed has an internal state
        that should **not** be updated in every iteration of a time step,
        but only one time when the computations for the
        current time step have converged (or have been terminated without
        reaching convergence).
        
        An example of a device's internal state that must be updated
        with this method is the temperature of a storage tank.
        
        Returns
        -------
        None.

        """
        return
    
class SystemInlet( Device ):
    """
    This simple class has the goal of converting the
    demand conditions under which the thermal system is
    operating (i.e., the flowrate that enters the heating system
    and the temperature of the entering fluid) to
    a format that the other devices of the thermal
    system can process.
    
    Like other device-type classes, `SystemInlet` instances have
    an attribute of the class :ref:`Outlet <class_outlet>`,
    which can be used to establish connections with other devices of the
    system. The flow conditions assgined to this `Outlet` represent the
    flow that is entering the thermal system.
    
    Attributes
    ----------
    outlet : :ref:`Outlet <class_outlet>`
        Object that is used to establish
        connections between the devices of the system. In the case of
        `SystemInlet` instances, it stores the conditions of the flow
        that is entering the thermal system.
        
    Attributes updated by compute_outputs
    -------------------------------------
    convergence : bool
        In the case of `SystemInlet` instances, this attribute is set
        to `False` on the first iteration of each time step,
        and to `True` on the next ones.
        See the attribute `convergence`
        in the :doc:`documentation of the Device base class
        </devices/device_class>`.
        
    Methods
    -------
    compute_outputs
        Method to compute the outputs of the `SystemInlet` instance.
        For this class, this amounts to imposing the flow conditions
        on the object's :ref:`Outlet <class_outlet>` instance
        (attribute `outlet`).
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    Examples
    --------
    
    .. code-block:: python
        
        from sercpy.devices import SystemInlet
        from sercpy.devices import HeatExchanger
        
        system_inlet = SystemInlet()
        
        # heat_exchanger_1 represents the system's device that receives the
        # heat transfer fluid as it enters the heating system
        
        heat_exchanger_1 = HeatExchanger(
            
            rated_effectiveness = 0.85,
            rated_water_flowrate = 0.5, # kg/s
            
            )
        
        # A connection is established between system_inlet and heat_exchanger_1
        heat_exchanger_1.set_connections( inlet_source = system_inlet.outlet )
    
    """
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if iteration_number == 0:
            
            self.outlet.flowrate = operating_conditions[ "flowrate" ]
            self.outlet.state = operating_conditions[ "fluid" ].state( T = operating_conditions[ "T_in" ] )
            self._convergence = False
            return
        
        self._convergence = True