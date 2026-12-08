# -*- coding: utf-8 -*-
"""
Created on Fri Nov 13 16:14:16 2026

@author: Adrian Riebel Brummer
"""

from .devices import Outlet, Device
from .units import get_unit_types, convert_units
import warnings

class Pump( Device ):
    r"""
    Model for a pump with controllable flowrate.
    
    It imposes a flowrate based on a control signal. The flowrate imposed is proportional
    to the control signal received (in the range 0-1). When the control signal is equal to `1`,
    the flowrate imposed is equal to the rated flowrate specified by the user at initialization.
    
    When the control signal corresponds to a flowrate that is less than the minimum flowrate
    specified by the user at initialization, the flowrate is automatically set to zero. If the
    minimum flowrate is not specified by the user, its value is set to 1% of the rated flowrate.
    
    Moreover, when a flowrate is being imposed as a condition in its inlet, it
    checks whether this flow matches the flowrate that the pump is producing.
    
    It also computes the power consumption of the pump, based on the assumption that:
        
    .. math::
        
        P \; \propto \; Q^3
        
    where :math:`P` is the power of the pump and :math:`Q` is the flowrate.
    
    Parameters
    ----------
    fluid : :doc:`Fluid </fluids/fluid_class>`
        Model for the fluid that is propelled by the pump.
    
    rated_flowrate : float
        Rated flowrate of the pump. It is the flowrate imposed by the pump when
        the control signal it receives is equal to `1`.
    
    flowrate_units : str, optional
        Flowrate units in which the rated_flowrate **and the minimum_flowrate**
        are being specified. If not provided, `"kg/s"` is assumed. Volumetric flowrate units
        are accepted as well; nevertheless, using volumetric flowrate units can slow down a
        a simulation. See :doc:`/units/units`.
    
    rated_power : float, optional
        Power used by the pump when it produces its rated flowrate. If not provided,
        power consumption is not considered (the attribute `power` is set to zero).
    
    power_units : str, optional
        Units in which `rated_power` is being specified. If not provided, `"W"`
        is assumed. See :doc:`/units/units`.
    
    minimum_flowrate : str, optional
        Minimum flowrate that the pump can produce. When the flowrate computed for a certain control
        signal is less than this value, the flowrate is set to zero. If not provided,
        it is assumed to be 1% of the rated flowrate specified.
    
    Attributes
    ----------
    outlet : :ref:`Outlet <class_outlet>`
        Instance of the class sercpy.devices.Outlet representing the outlet of the pump.
    
    inlet : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing an outlet of another device from which the
        `Pump` instance takes its inputs. It must be set with the
        method `Pump.set_connections`.
    
    controller : :doc:`Controller </devices/controller/controller>`
        Object that represents the controller of the pump. It must be set with
        the method `Pump.set_connections`.
    
    fluid : :doc:`Fluid </fluids/fluid_class>`
        Fluid impelled by the pump.
    
    rated_flowrate : float
        Rated flowrate of the pump, in kg/s or m3/s (see `flowrate_units`).
        It is the same as the value introduced by the
        user at initialization, expressed in SI units.
    
    minimum_flowrate : float
        Minimum flowrate of the pump. It is the same as the value introduced
        by the user at initialization, expressed in SI units.
    
    convergence : bool
        Boolean value stating whether convergence was achieved the last time the
        method Pump.compute_outputs was called. For all devices, convergence depends on
        whether the inputs of are similar
        enough in consecutive iterations of a simulation time step,
        so that no further computation is needed. In the case of the pump, it also
        depends on whether the flowrate it is imposing coincides with the flowrate
        it is receiving.
    
    power : float
        Power used by the pump (W).
        This attribute gets updated every time the
        method 'Pump.compute_outputs' is called.
        
    Methods
    -------
    compute_outputs
        Method to compute the outputs of the `Pump` instance.
        
        The following attributes of the `Pump` instance are updated when this method
        is called (unless convergence is achieved; in that case only that attribute is updated):
            
            - convergence
            - outlet (state and flowrate)
            - power
        
        See :doc:`Device.compute_outputs </devices/device_methods/compute_outputs>`
        for more details.
    
    set_connections
        Establish the devices to which the pump is connected.
        
        Expected keyword arguments:
            
            - `inlet`
            - `controller`
        
        See :doc:`Device.set_connections </devices/device_methods/set_connections>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria of the
        `Pump` instance inside a simulation.
        
        See :doc:`Device.set_convergence_criteria </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    compute_input_convergence
        Determine whether the inputs received by the `Pump`
        instance in subsequent iterations
        of a simulation time step have converged.
        
        See :doc:`Device.compute_input_convergence </devices/device_methods/compute_input_convergence>`
        for more details.
    
    """
    
    def __init__(
            
            self,
            fluid,
            rated_flowrate, *,
            flowrate_units = None,
            rated_power = None,
            power_units = None,
            minimum_flowrate = None, ):
        
        if fluid is None:
            raise TypeError("Pump: Argument 'fluid' cannot be None.")
        
        if rated_flowrate is None:
            raise TypeError("Pump: Argument 'rated_flowrate' cannot be None.")
        
        fluid = self._validate_argument( "fluid", fluid )
        rated_flowrate = self._validate_argument( "rated_flowrate", rated_flowrate )
        flowrate_units = self._validate_argument("flowrate_units", flowrate_units)
        rated_power = self._validate_argument("rated_power", rated_power)
        power_units = self._validate_argument("power_units", power_units)
        minimum_flowrate = self._validate_argument( "minimum_flowrate", minimum_flowrate )
        
        self._fluid = fluid
        
        if flowrate_units is not None:
            self._rated_flowrate = convert_units( rated_flowrate, flowrate_units, 'kg/s', density = self._fluid.D_ref )
        else:
            self._rated_flowrate = rated_flowrate
            
        if minimum_flowrate is not None:
            self._minimum_flowrate = minimum_flowrate
            if not ( self._minimum_flowrate < self._rated_flowrate ):
                raise ValueError("Pump: Argument 'minimum_flowrate' must be smaller than 'rated_flowrate'.")
        else:
            self._minimum_flowrate = self._rated_flowrate*1e-2
        
        if self._fluid.fluid_name == 'Water':
            self._water_equivalent_flowrate = self._rated_flowrate
        else:
            self._water_equivalent_flowrate = self._rated_flowrate * self._fluid.cp_ref / 4184
        
        if rated_power is None:
            rated_power = 0
        
        if power_units is None:
            power_units = 'W'
        
        self._rated_power = convert_units( rated_power, power_units, "W" )
        
        self.outlet = Outlet()
        
        self.outlet.flowrate = 0
        self.outlet.state = self._fluid.state( T = self._fluid.T_ref )
        
    @property
    def fluid(self):
        """
        Instance of sercpy.fluids.Fluid that represents the fluid
        propelled by the pump
        """
        return self._fluid
        
    @property
    def rated_flowrate( self ):
        "Rated flowrate of the pump, in kg/s."
        return self._rated_flowrate
    
    @property
    def minimum_flowrate( self ):
        "Minimum flowrate of the pump in kg/s."
        return self._minimum_flowrate
        
    
    @property
    def convergence(self):
        "Boolean value stating whether convergence was achieved the last time the method Pump.compute_outputs was called. The concept of 'convergence' refers to whether the inputs of the `Pump` instance are similar enough in consecutive iterations of a simulation time step, so that no further computation is needed."
        if not hasattr( self, "_convergence" ):
            raise AttributeError("Pump: Attribute 'convergence' has not been computed yet. This attribute gets updated when the method 'Pump.compute_outputs' is called.")
        return self._convergence
    
    @property
    def power(self):
        "Power used by the pump (W). This attribute gets updated every time the method 'Pump.compute_outputs' is called."
        if not hasattr( self, "_power" ):
            raise AttributeError("Pump: Attribute 'power' has not been computed yet. This attribute gets updated when the method 'Pump.compute_outputs' is called.")
        return self._power
    
    def _validate_argument( self, argument_name, value ):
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
        
        if type( argument_name ) is not str:
            raise TypeError("Pump._validate_argument: Argument 'argument_name' must be a string.")
            
        if value is None:
            return None
        
        if argument_name == 'fluid':
            
            from .fluids import Fluid
            if not isinstance(value, Fluid):
                raise TypeError("Pump: Argument 'fluid' must be an instance of sercpy.fluids.Fluid.")
            if value.T_ref is None:
                raise AttributeError("Pump: fluid provided does not have reference properties. To fix this, assign a reference temperature (parameter 'T_ref') when initializing the fluid.")
        
        if argument_name in [
                
                "rated_flowrate",
                "rated_power", ]:
            
            try:
                value = float( value )
            except:
                raise TypeError(f"Pump: Argument '{argument_name}' must be convertible to type 'float'.")
            
            if not value > 0:
                raise ValueError(f"Pump: Argument '{argument_name}' must be larger than zero.")
                
        if argument_name == "minimum_flowrate":
            try:
                value = float( value )
            except:
                raise TypeError("Pump: Argument 'minimum_flowrate' must be convertible to type 'float'.")
            if not value >= 0:
                raise ValueError("Pump: Argument 'minimum_flowrate' must be >= 0.")
        
        if argument_name == "power_units":
            
            if type(value) is not str:
                raise TypeError("Pump: Argument 'power_units' must be a string.")
            
            if get_unit_types( value ) != "power":
                raise ValueError(f"Pump: Argument 'power_units' ( value specified: '{value}' ) was not recognized as a power unit.")
            
        if argument_name == "flowrate_units":
            
            if type(value) is not str:
                raise TypeError("Pump: Argument 'flowrate_units' must be a string.")
                
            try:
                assert get_unit_types( value ) in [ 'volume / time', 'mass / time' ]
            except:
                raise ValueError(f"Pump: Argument 'flowrate_units' ( value specified: '{value}' ) was not recognized as a flowrate unit.")
        
        return value
        
    def set_connections( self, *, inlet = None, controller = None ):
        """
        Expected keyword arguments:
            
            - `inlet`
            - `controller`
        
        See :doc:`Device.set_connections </devices/device_methods/set_connections>`
        for more details.

        Returns
        -------
        None.

        """
        
        super().set_connections( inlet = inlet, controller = controller )
        
    def _flow_convergence(self, flowrate_in, flowrate_out):
        """
        Method that returns the boolean value `True` if
        the flowrate that the pump is receiving is close enough
        to the flowrate it is producing.
        
        The criteria for convergence is based on the value
        `relative_convergence` specified with the method
        :doc:`Pump.set_convergence_criteria </devices/device_methods/set_convergence_criteria>`.

        Parameters
        ----------
        flowrate_in : float
            Flowrate received by the pump.
        
        flowrate_out : float
            Flowrate produces by the pump.

        Returns
        -------
        bool
            Value stating whether convergence between the flowrate
            received by the pump and the flowrate produced with it have
            achieved convergence.

        """
        
        if flowrate_in == 0 or flowrate_out == 0:
            return flowrate_in == flowrate_out
        elif flowrate_in != flowrate_out:
            return abs( flowrate_in - flowrate_out ) / min( [ flowrate_in  , flowrate_out ] ) <= self._relative_tolerance
        return True
        
    def compute_outputs( self, operating_conditions, iteration_number ):
        """
        Method to compute the outputs of the pump.
        
        The following attributes of the `Pump` instance are updated when this method
        is called (unless convergence is achieved; in that case only that attribute is updated):
            
            - convergence
            - outlet (state and flowrate)
            - power
            
        See :doc:`Device.compute_outputs </devices/device_methods/compute_outputs>`
        for more details.
        
        Parameters
        ----------
        operating_conditions : dict
            Dictionary returned by an
            :doc:`OperatingConditions </operating_conditions/operating_conditions>`
            instance when its method `get_conditions` is called.
            This parameter is actually not used.
        
        iteration_number : int
            Number of the iteration.
        
        Returns
        -------
        None
        
        """
        
        if type( operating_conditions ) is not dict:
            raise TypeError("AutomaticBoiler.compute_outputs: Argument 'operating_conditions' must be a dictionary.")
        
        if not ( type( iteration_number ) is int and iteration_number >= 0 ):
            raise TypeError("Pump.compute_outputs: Parameter 'iteration_number' must be an 'int'. Its value msut be >= 0.")
        
        if not hasattr( self, "inlet" ):
            raise AttributeError( "Pump.compute_outputs: 'inlet' has not been defined. Use the method Pump.set_connections." )
        
        if not hasattr( self, "controller" ):
            raise AttributeError( "Pump.compute_outputs: 'controller' has not been defined. Use the method Pump.set_connections." )
        
        try:
            flowrate_in = self.inlet.flowrate
            state_in = self.inlet.state
            control_signal_value = self.controller.control_signal
        except AttributeError:
            self._convergence = False
            return
        
        if state_in.fluid is not self._fluid:
            raise ValueError("Pump.compute_outputs: Fluid entering the pump is not the one expected. The expected fluid is the instance of sercpy.fluids.Fluid provided at initialization through the parameter 'fluid'.")
        
        if iteration_number == 0:
            prior = False
        else:
            prior = True
        
        flowrate_out = control_signal_value * self._rated_flowrate
        
        if flowrate_out < self._minimum_flowrate and abs( flowrate_out - self._minimum_flowrate ) / self._minimum_flowrate < 1e-2:
            flowrate_out = self._minimum_flowrate
        elif flowrate_out < self._minimum_flowrate:
            flowrate_out = 0
        
        if self._rated_power == 0:
            self._power = 0
        else:
            self._power = self._rated_power * ( flowrate_out / self._rated_flowrate )**3
            
        self.outlet.flowrate = flowrate_out
        
        if flowrate_out == 0:
            self.outlet.state = state_in.fluid.state( T = max( [ state_in.fluid.T_min, operating_conditions[ 'Tamb' ] ] ) )
        else:
            self.outlet.state = state_in
        
        prior = prior and self._flow_convergence( flowrate_in, flowrate_out )
        
        self.compute_input_convergence( prior = prior )