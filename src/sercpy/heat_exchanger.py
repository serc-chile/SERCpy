# -*- coding: utf-8 -*-
"""
Created on Wed Nov 11 16:07:23 2026

@author: Adrian Riebel Brummer
"""

from .devices import Device, Outlet
import numpy as np
from .units import get_unit_types, convert_units

class HeatExchanger( Device ):
    r"""
    Model for a counter-flow :math:`\varepsilon`-NTU heat exchanger.
    
    If not enough parameters are provided, the model is automatically converted
    to a constant-effectiveness heat exchanger. The drawback of this model,
    as its name suggests, is that effectiveness is not
    computed as a function of the operating flowrates.
    
    In order for the :math:`\varepsilon`-NTU model to be applied, the overall heat
    transfer coefficient (also called "UA") must be either provided by the user or
    computed internally. For the latter option, the following parameters must be
    specified:
        
        - The **rated effectiveness**, i.e., the effectiveness of the heat exchanger when it operates under nominal conditions.
        - The **rated flowrates**, i.e., the nominal flowrates with which the heat exchanger is meant to operate.
        
    If only the rated effectiveness of the heat exchanger is provided, constant effectiveness is assumed.
    
    Parameters
    ----------
    UA : float
        Overall heat transfer coefficient of the heat exchanger (W/K).
        If provided, `rated_effectiveness` and `rated_water_flowrate` are ignored.
    
    rated_effectiveness : float
        Rated effectiveness of the heat exchanger (i.e., under nominal conditions).
        Valid range: `0.05 <= rated_effectiveness <= 0.999`.
        This parameter must be specified if `UA` is not provided.
        If provided along with `rated_water_flowrate`,
        `UA` is computed from these two parameters.
        Otherwise, constant effectiveness is assumed.
    
    rated_flowrate : float
        Nominal flowrate on **both** sides of the heat exchanger (i.e. source side
        and load side). If both sides of the heat exchanger operate with different flowrates,
        the parameters `rated_flowrate_source` and `rated_flowrate_load` should be
        used instead of this one. The units are 'kg/s' unless a different unit is declared
        through the parameter `flowrate_units`.
        
    fluid : :doc:`Fluid </fluids/fluid_class>` or str
        Heat transfer fluid on **both** sides of the heat exchanger.
        If the value provided is a string, it must be a valid name to
        initialize an instance of :doc:`sercpy.fluids.Fluid </fluids/fluid_class>`.
        This parameter is only taken into account if the parameter
        `rated_flowrate` is also used. If the parameters
        `rated_flowrate_source` and `rated_flowrate_load` are
        used instead to declare different flowrates
        on both sides of the heat exchanger, then the parameters
        `fluid_source` and `fluid_load` should be used to declare the
        fluids used on each side. If this
        parameter is not provided, water is assumed 
        by default.
    
    rated_flowrate_source : float
        Nominal flowrate on the source side of the heat exchanger.
        This parameter must be provided along with `rated_flowrate_load`.
        The units are 'kg/s' unless a different unit is declared
        through the parameter `flowrate_units`.
    
    rated_flowrate_load : :doc:`Fluid </fluids/fluid_class>` or str
        Nominal flowrate on the load side of the heat exchanger.
        This parameter must be provided along with `rated_flowrate_source`.
        The units are 'kg/s' unless a different unit is declared
        through the parameter `flowrate_units`.
    
    fluid_source : :doc:`Fluid </fluids/fluid_class>` or str
        Heat transfer fluid on the source side of the heat exchanger.
        If the value provided is a string, it must be a valid name to
        initialize an instance of :doc:`sercpy.fluids.Fluid </fluids/fluid_class>`.
        This parameter is only taken into account if the parameters
        `rated_flowrate_source` and `rated_flowrate_load` are also used. 
        If not provided, water is assumed by default.
    
    fluid_load : :doc:`Fluid </fluids/fluid_class>` or str
        Heat transfer fluid on the load side of the heat exchanger.
        If the value provided is a string, it must be a valid name to
        initialize an instance of :doc:`sercpy.fluids.Fluid </fluids/fluid_class>`.
        This parameter is only taken into account if the parameters
        `rated_flowrate_source` and `rated_flowrate_load` are also used. 
        If not provided, water is assumed by default.
    
    flowrate_units : str
        Units in which the parameters `rated_flowrate`, `rated_flowrate_source`,
        and `rated_flowrate_load` (not all of them are mandatory at the same time)
        are being provided. Both volumetric flowrate and mass flowrate units are
        valid. See :doc:`Units </units/units>`
    
    release_vapor : bool, optional
        If this parameter is set to `True`, the vapor produced when the saturation
        temperature of the load flow is achieved will be released and
        replaced with water from the distribution network. This mode is only available
        when water is used as heat transfer fluid. This parameter defaults to `True`.
    
    vapor_tolerance : float, optional
        Only relevant if `release_vapor` is set to `True`. This argument defines
        the relative difference allowed between the vapor flowrate being released
        and the water flowrate being introduced from the distribution network to
        replace it. Allowed range: `1e-8` to `1e-1`. If not provided, it defaults to `1e-3`.
        
    max_iterations : int, optional
        Maximum number of iterations allowed when computing the vapor
        being released due to boiling of the heat transfer fluid.
        If not provided, it defaults to `30`.
        
    Attributes
    ----------
    outlet_source : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing the outlet on the source side (or hot side) of the heat exchanger.
    
    outlet_load : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing the outlet on the load side (or cold side) of the heat exchanger.
        
    inlet_source : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing an outlet of another device from which the
        heat source flow of the heat exchanger comes. It must be set with the
        method `HeatExchanger.set_connections`.
    
    inlet_load : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing an outlet of another device from which the
        heat load flow of the heat exchanger comes. It must be set with the
        method `HeatExchanger.set_connections`.
    
    constant_effectiveness : bool
        Boolean value with the value `True` if the constant
        effectiveness model is being used instead of the effectiveness-NTU model.
        
    Attributes updated by the method compute_outputs
    ------------------------------------------------
    convergence : bool
        Boolean value stating whether convergence was achieved
        when computing the heat exchanger's outputs.
        See the attribute `convergence`
        in the :doc:`documentation of the Device base class
        </devices/device_class>`.
    
    effectiveness : float
        Effectiveness of the heat exchanger. This value is **only** updated
        by the method `compute_outputs` if the math:`\varepsilon`-NTU model
        is used by the `HeatExchanger` instance. Otherwise, the constant
        effectiveness model is used, and this attribute is therefore a constant.
    
    useful_power : float
        Useful power transferred to the load flow (W). The word 'useful'
        is used to differentiate this value from the power used to
        generate undesired vapor that is then released.
    
    wasted_power : float
        Thermal power used to generate undesired vapor that is then
        released (W).
    
    vapor_flowrate : float
        Undesired vapor being released from the heat exchanger (kg/s).
    
    iterations : int
        Number of internal iterations carried out when computing the
        heat exchanger's outputs.
    
    vapor_release_convergence : bool
        Boolean value stating whether the algorithm for computing the vapor
        release reached convergence when computing the heat exchanger's outputs.
        If no vapor is released, this value is set to `True`.
    
    Methods
    -------
    compute_outputs
        Method to compute the outputs of the `HeatExchanger` instance.
        Besides the flow conditions in the heat exchanger's
        :ref:`outlets <class_outlet>`, the attributes listed
        in the section "Attributes updated by the
        method compute_outputs" are updated by this method.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_connections
        Establish the devices to which the pump is connected.
        Expected keyword arguments are `inlet` and `controller`.
        See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria of the
        `Pump` instance inside a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    """
    
    # compute_input_convergence
    #     Determine whether the inputs received by the `Pump`
    #     instance in subsequent iterations
    #     of a simulation time step have converged.
    #     See :doc:`Device.compute_input_convergence
    #     </devices/device_methods/compute_input_convergence>`
    #     for more details.
    
    def __init__( self, *,
                  UA = None,
                  rated_effectiveness = None,
                  rated_flowrate = None,
                  fluid = None,
                  rated_flowrate_source = None,
                  rated_flowrate_load = None,
                  fluid_source = None,
                  fluid_load = None,
                  flowrate_units = None,
                  release_vapor = None,
                  vapor_tolerance = None,
                  max_iterations = None ):
        
        # Validate arguments
        UA = self._validate_argument("UA", UA)
        rated_effectiveness = self._validate_argument("rated_effectiveness", rated_effectiveness)
        rated_flowrate = self._validate_argument("rated_flowrate", rated_flowrate)
        fluid = self._validate_argument("fluid", fluid)
        rated_flowrate_source = self._validate_argument("rated_flowrate_source", rated_flowrate_source)
        rated_flowrate_load = self._validate_argument("rated_flowrate_load", rated_flowrate_load)
        fluid_source = self._validate_argument("fluid_source", fluid_source)
        fluid_load = self._validate_argument("fluid_load", fluid_load)
        flowrate_units = self._validate_argument("flowrate_units", flowrate_units)
        release_vapor = self._validate_argument("release_vapor", release_vapor)
        vapor_tolerance = self._validate_argument("vapor_tolerance", vapor_tolerance)
        max_iterations = self._validate_argument("max_iterations", max_iterations)
            
        if UA is None and rated_effectiveness is None:
            raise ValueError("HeatExchanger: At least one of the parameters 'UA' and 'rated_effectiveness' must be provided.")
        
        # Case 1: UA is provided directly
        elif UA is not None:
            self._UA = UA
        
        # Case 2: UA is computed from rated_effectiveness, rated_flowrate_source and rated_flowrate_load
        elif rated_flowrate_source is not None or rated_flowrate_load is not None:
            
            if rated_flowrate_source is None or rated_flowrate_load is None:
                raise TypeError("HeatExchanger: If one of the parameters 'rated_flowrate_source' and 'rated_flowrate_load' is provided, both of them must be provided.")
            
            if fluid_source is not None or fluid_load is not None:
                if fluid_source is None or fluid_load is None:
                    raise TypeError("HeatExchanger: If one of the parameters 'fluid_source' and 'fluid_load' is provided, both of them must be provided.")
            else:
                from .fluids import Fluid
                fluid_source = Fluid( 'water', p = 200000, T_ref = 50 )
                fluid_load = fluid_source
                
            if flowrate_units is not None:
                rated_flowrate_source = convert_units( rated_flowrate_source, flowrate_units, 'kg/s', density = fluid_source.D_ref )
                rated_flowrate_load = convert_units( rated_flowrate_load, flowrate_units, 'kg/s', density = fluid_load.D_ref )
            
            C_source, C_load = fluid_source.cp_ref * rated_flowrate_source, fluid_load.cp_ref * rated_flowrate_load
            C_min, C_max = min( [ C_source, C_load ] ), max( [ C_source, C_load ] )
            
            C_rel = C_min / C_max
            assert C_rel <= 1
            
            if 1 - C_rel < 1e-8:
                self._UA = C_min * rated_effectiveness / ( 1 - rated_effectiveness )
            else:
                NTU = float( np.log( ( 1 - C_rel*rated_effectiveness ) / ( 1 - rated_effectiveness ) ) / ( 1 - C_rel ) )
                assert NTU > 0
                self._UA = NTU * C_min
        
        # Case 3: UA is computed from rated_effectiveness and rated_flowrate
        elif rated_flowrate is not None:
            
            if fluid is None:
                from .fluids import Fluid
                fluid = Fluid( 'water', p = 200000, T_ref = 50 )
            
            if flowrate_units is not None:
                rated_flowrate = convert_units( rated_flowrate, flowrate_units, 'kg/s', density = fluid.D_ref )
            
            C = fluid.cp_ref * rated_flowrate
            
            self._UA = C * rated_effectiveness / ( 1 - rated_effectiveness )
        
        # Case 4: Only effectiveness is provided. Constant-effectiveness model is used
        else:
            self._rated_effectiveness = rated_effectiveness
            self._UA = None
            
        if release_vapor is None:
            self._release_vapor = True
        else:
            self._release_vapor = release_vapor
        
        if vapor_tolerance is None:
            self._vapor_tolerance = 1e-3
        else:
            self._vapor_tolerance = vapor_tolerance
        
        if max_iterations is None:
            self._max_iterations = 30
        else:
            self._max_iterations = max_iterations
            
        self.outlet_source = Outlet()
        self.outlet_load = Outlet()
    
    @property
    def constant_effectiveness(self):
        "Boolean value with the value 'True' if the constant effectiveness model is being used instead of the effectiveness-NTU model."
        return self._UA is None
    
    @property
    def effectiveness(self):
        "Effectiveness of the heat exchanger. If the effectiveness-NTU model is being used, it corresponds to the value obtained the last time the method 'HeatExchanger.compute_outputs' was called. Otherwise, it is the constant effectiveness of the heat exchanger."
        if self._UA is None:
            return self._rated_effectiveness
        if not hasattr( self, "_effectiveness" ):
            raise AttributeError("HeatExchanger: Attribute 'effectiveness' has not been computed yet. This attribute gets computed after calling the method HeatExchanger.compute_outputs.")
        return self._effectiveness
    
    @property
    def useful_power(self):
        "Useful power transferred to the load flow (W). The word 'useful' is used to differentiate this value from the power used to generate undesired vapor that is then released. This attribute gets updated every time the method 'HeatExchanger.compute_outputs' is called."
        if not hasattr( self, "_useful_power" ):
            raise AttributeError("HeatExchanger: Attribute 'useful_power' has not been computed yet. This attribute gets updated when the method 'HeatExchanger.compute_outputs' is called.")
        return self._useful_power
    
    @property
    def wasted_power(self):
        "Thermal power used to generate undesired vapor that is then released (W). This attribute gets updated every time the method 'HeatExchanger.compute_outputs' is called."
        if not hasattr( self, "_wasted_power" ):
            raise AttributeError("HeatExchanger: Attribute 'wasted_power' has not been computed yet. This attribute gets updated when the method 'HeatExchanger.compute_outputs' is called.")
        return self._wasted_power
    
    @property
    def vapor_flowrate(self):
        "Undesired vapor being released from the heat exchanger (kg/s). This attribute gets updated every time the method 'HeatExchanger.compute_outputs' is called."
        if not hasattr( self, "_vapor_flowrate" ):
            raise AttributeError("HeatExchanger: Attribute 'vapor_flowrate' has not been computed yet. This attribute gets updated when the method 'HeatExchanger.compute_outputs' is called.")
        return self._vapor_flowrate

    @property
    def iterations(self):
        "Number of iterations carried out the last time the method HeatExchanger.compute_outputs was called. An iteration process is only necessary when undesired vapor is being produced and released on the load side of the heat exchanger."
        if not hasattr( self, "_iterations" ):
            raise AttributeError("HeatExchanger: Attribute 'iterations' has not been computed yet. This attribute gets computed after calling the method HeatExchanger.compute_outputs.")
        return self._iterations
    
    @property
    def vapor_release_convergence(self):
        "Boolean value stating whether convergence for the vapor release modeling was achieved the last time the method HeatExchanger.compute_outputs was called. If no vapor is released, this value will be True."
        if not hasattr( self, "_vapor_release_convergence" ):
            raise AttributeError("HeatExchanger: Attribute 'vapor_release_convergence' has not been computed yet. This attribute gets computed after calling the method HeatExchanger.compute_outputs.")
        return self._vapor_release_convergence
        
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
            raise TypeError("HeatExchanger._validate_argument: Argument 'argument_name' must be a string.")
        
        if value is None:
            return None
        
        if argument_name == "UA":
            try:
                value = float( value )
            except:
                raise TypeError("HeatExchanger: Argument 'UA' must be convertible to type 'float'.")
            if not value > 0:
                raise ValueError("HeatExchange: Argument 'UA' must be > 0.")
        
        if argument_name == "rated_effectiveness":
            try:
                value = float( value )
            except:
                raise TypeError("HeatExchanger: Argument 'rated_effectiveness' must be convertible to type 'float'.")
            
            if not ( value >= 0.001 and value <= 0.999 ):
                raise ValueError("HeatExchanger: Argument 'rated_effectiveness' must be in the range 0.001 <= rated_effectiveness <= 0.999.")
        
        if argument_name in [
                
                "rated_flowrate",
                "rated_flowrate_source",
                "rated_flowrate_load" ]:
            try:
                value = float( value )
            except:
                raise TypeError(f"HeatExchanger: Argument '{argument_name}' must be convertible to type 'float'.")
            
            if not value > 0:
                raise ValueError("HeatExchanger: Argument '{argument_name}' must be > 0.")
        
        if argument_name in [
                
                "fluid",
                "fluid_source",
                "fluid_load", ]:
            
            from .fluids import Fluid, FluidNameError
            
            if not ( isinstance( value, Fluid ) or type( value ) is str ):
                raise TypeError(f"HeatExchanger: Argument '{argument_name}' must be either a string or and instance of sercpy.fluids.Fluid.")
            
            if type( value ) is str:
                try:
                    value_2 = Fluid( value, p = 200000, T_ref = 50 )
                except FluidNameError:
                    raise TypeError(f"HeatExchanger: Argument '{argument_name}' (value: '{value}') is not a valid name to initialize an instance of sercpy.fluids.Fluid.")
                value = value_2
            
            if value.T_ref is None:
                raise AttributeError(f"HeatExchanger: Argument '{argument_name}' (instance of sercpy.fluids.Fluid) does not have reference properties. To fix this, assign a reference temperature (parameter 'T_ref') when initializing the fluid.")
        
        if argument_name == "flowrate_units":
            if not type( value ) is str:
                raise TypeError("HeatExchanger: Argument 'flowrate_units' must be a string.")
            try:
                assert get_unit_types( value ) in [ 'mass / time', 'volume / time' ]
            except:
                raise ValueError(f"HeatExchanger: Argument 'flowrate_units' (value: {value}) was not identified as a flowrate unit.")
        
        if argument_name == "release_vapor":
            if not ( type(value) is bool or value in [ 0, 1 ] ):
                raise TypeError("HeatExchanger: Argument 'release_vapor' must be a boolean value.")
            value = bool(value)
        
        if argument_name == "vapor_tolerance":
            try:
                value = float( value )
            except:
                raise TypeError("HeatExchanger: Argument 'vapor_tolerance' must be converible to type 'float'.")
            if not ( value >= 1e-8 and value <= 1e-1 ):
                raise ValueError("HeatExchanger: Argument 'vapor_tolerance' must be in the range 1e-8 <= vapor_tolerance <= 1e-1.")
        
        if argument_name == "max_iterations":
            try:
                assert value.is_integer()
                value = int( value )
            except:
                raise TypeError("HeatExchanger: Argument 'max_iterations' must be an integer value.")
                
            if not ( value >= 3 and value <= 300 ):
                raise ValueError("HeatExchanger: Argument 'max_iterations' must be in the range 3 <= max_iterations <= 300.")
        
        return value
    
    def _compute_effectiveness(self, flowrate_source, cp_source, flowrate_load, cp_load):
        
        if self._UA is None:
            return self._rated_effectiveness
        
        C_min = min([ flowrate_source*cp_source, flowrate_load*cp_load ])
        C_max = max([ flowrate_source*cp_source, flowrate_load*cp_load ])
        C_rel = C_min/C_max
        assert C_rel <= 1
        if C_min == 0:
            epsilon = 1
        else:
            NTU = self._UA/C_min
            if abs( 1 - C_rel ) < 1e-8:
                epsilon = NTU/(1 + NTU)
            else:
                epsilon = float( ( 1 - np.exp( -NTU * ( 1 - C_rel ) ) ) / ( 1 - C_rel * np.exp( -NTU * ( 1 - C_rel ) ) ) )
        return epsilon
    
    def set_connections( self, *, inlet_source = None, inlet_load = None ):
        """
        Specify the devices to which the heat exchanger's inlet ports are connected.
        
        Both arguments must be instances of :ref:`sercpy.devices.Outlet <class_outlet>`.
        
        Inlets can be re-defined as many times as needed by using this method.
        
        The method does not expect both inlets to be defined at the same time. However, both inlets must be defined before
        carrying out a simulation using the `HeatExchanger` instance.
        
        Parameters
        ----------
        inlet_source : :ref:`Outlet <class_outlet>`
            Inlet on the source side (or hot side) of the heat exchanger.
        
        inlet_load : :ref:`Outlet <class_outlet>`
            Inlet on the load side (or cold side) of the heat exchanger.
        
        """
        
        super().set_connections( inlet_source = inlet_source, inlet_load = inlet_load )
    
    def compute_outputs( self, operating_conditions = None, iteration_number = None, *,
                         flowrate_source = None, state_in_source = None,
                         flowrate_load = None, state_in_load = None,
                         Tmains = None, ):
        r"""
        Method to compute the outputs of the heat exchanger.
        
        The following attributes of the `HeatExchanger` instance are updated when this method is called (unless convergence is achieved; in that case only that attribute is updated):
            
            - convergence
            - outlet_source (state and flowrate)
            - outlet_load (state and flowrate)
            - effectiveness. This attribute gets updated only if the :math:`\varepsilon`-NTU model is being used
            - useful_power
            - wasted_power
            - vapor_flowrate
            - iterations
            - vapor_release_convergence
        
        **The first two parameters are meant to be used in the context of a simulation.
        All the other parameters are keyword-only and are meant for users to obtain results outside of simulations.**
        
        Parameters
        ----------
        operating_conditions : dict
            Dictionary returned by an :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance when its method `get_conditions` is called.
        
        iteration_number : int
            Number of the iteration.
        
        flowrate_source : float
            Mass flowrate on the source side (or hot side) of the heat exchanger (kg/s).
        
        state_in_source : :doc:`FluidState </fluids/fluidstate_class>`
            Thermodynamic state of the fluid entering the heat exchanger in its source side (or hot side).
        
        flowrate_load : float
            Mass flowrate on the load side (or cold side) of the heat exchanger (kg/s).
        
        state_in_load : :doc:`FluidState </fluids/fluidstate_class>`
            Thermodynamic state of the fluid entering the heat exchanger in its load side (or cold side).
        
        Tmains : float, optional
            Temperature of the water in the distribution network. This parameter
            is only needed when the fluid in the load side of the heat exchanger
            is water, and if the parameter `release_vapor` was set to `True` at
            initialization (or if this parameter was omitted, since `True` is its
            default value).
        
        Returns
        -------
        None
        
        """
        
        if operating_conditions is None and iteration_number is None:
            if any([ variable is None for variable in [ flowrate_source, state_in_source, flowrate_load, state_in_load ] ]):
                raise TypeError("HeatExchanger.compute_outputs: Not all parameters needed for manual mode were provided. Parameters needed: flowrate_source, state_in_source, flowrate_load, state_in_load.")
            self._convergence = False
            
        elif operating_conditions is None or iteration_number is None:
            raise TypeError("HeatExchanger.compute_outputs: Both 'operating_conditions' and 'operating_conditions' must be provided in simulation mode. None of them must be provided in manual mode.")
        
        else:
            
            if type( operating_conditions ) is not dict:
                raise TypeError("HeatExchanger.compute_outputs: Parameter 'operating_conditions' must be a dictionary.")
            if not ( type( iteration_number ) is int and iteration_number >= 0 ):
                raise TypeError("HeatExchanger.compute_outputs: Parameter 'iteration_number' must be an 'int'. Its value msut be >= 0.")

            if not hasattr( self, "inlet_source" ):
                raise AttributeError( "HeatExchanger.compute_outputs: inlet_source has not been defined. Use the method HeatExchanger.set_connections." )
            if not hasattr( self, "inlet_load" ):
                raise AttributeError( "HeatExchanger.compute_outputs: inlet_load has not been defined. Use the method HeatExchanger.set_connections." )
            
            try:
                flowrate_source = self.inlet_source.flowrate
                state_in_source = self.inlet_source.state
                flowrate_load = self.inlet_load.flowrate
                state_in_load = self.inlet_load.state
            except AttributeError:
                self._convergence = False
                return
                
            if iteration_number == 0:
                self.compute_input_convergence( prior = False )
            else:
                self.compute_input_convergence()
                if self._convergence:
                    return
            
            Tmains = operating_conditions[ 'Tmains' ]
            
        self.outlet_source.flowrate = flowrate_source
        self.outlet_load.flowrate = flowrate_load
        
        if flowrate_source == 0 or flowrate_load == 0:
            
            if flowrate_source == 0 and flowrate_load != 0:
                self.outlet_source.state = state_in_source.fluid.state( T = max( [ state_in_source.fluid.T_min , state_in_load.T ] ) )
                self.outlet_load.state = state_in_load
                
            elif flowrate_source != 0 and flowrate_load == 0:
                self.outlet_source.state = state_in_source
                self.outlet_load.state = state_in_load.fluid.state( T = max( [ state_in_load.fluid.T_min , state_in_source.T ] ) )
                
            else:
                self.outlet_source.state = state_in_source.fluid.state( T = max( [ state_in_source.fluid.T_min , operating_conditions[ 'Tamb' ] ] ) )
                self.outlet_load.state = state_in_load.fluid.state( T = max( [ state_in_load.fluid.T_min , operating_conditions[ 'Tamb' ] ] ) )
                
            self._effectiveness = np.nan
            self._useful_power = 0
            self._wasted_power = 0
            self._vapor_flowrate = 0
            self._iterations = 0
            self._vapor_release_convergence = True
            return
        
        fluid_source = state_in_source.fluid
        fluid_load = state_in_load.fluid
        
        h_mains = fluid_load.state( T = Tmains ).h
        
        epsilon = self._compute_effectiveness( flowrate_source, state_in_source.cp, flowrate_load, state_in_load.cp)
        T_in_source = state_in_source.T
        
        self._effectiveness = epsilon
        
        if self._release_vapor and fluid_load.can_boil:
            
            if Tmains is None:
                raise TypeError("HeatExchanger.compute_outputs: Tmains must be provided if water is the load fluid and 'release_vapor' was set to 'True' at initialization (or was not provided).")
            
            flowrate_mains = 0
            it = 0
            
            while True:
                
                total_flowrate_load = flowrate_load + flowrate_mains
                total_h_in_load = ( flowrate_load*state_in_load.h + flowrate_mains*h_mains ) / total_flowrate_load
                total_T_in_load = fluid_load.state( h = total_h_in_load ).T
                
                if fluid_source.can_boil and total_T_in_load >= fluid_source.T_sat:
                    raise ValueError(f"HeatExchanger: Inlet load temperature ({ total_T_in_load } °C) is higher than (or equal to) the source fluid's saturation temperature: { fluid_source.T_sat } °C.")
                
                h_out_source_hyp = fluid_source.state( T = total_T_in_load ).h
                
                if T_in_source >= fluid_load.T_sat:
                    
                    if hasattr( fluid_load, "cp_ref" ):
                        load_liquid_cp = fluid_load.cp_ref
                    else:
                        load_liquid_cp = fluid_load.state( T = fluid_load.T_sat - 1.5 ).cp
                    
                    h_out_load_hyp = fluid_load.h_sat_liq + load_liquid_cp*(T_in_source - fluid_load.T_sat)
                else:
                    h_out_load_hyp = fluid_load.state( T = T_in_source ).h
                    
                Q_max = min( [ flowrate_source     * abs( h_out_source_hyp - state_in_source.h  ),
                               total_flowrate_load * abs( h_out_load_hyp   - total_h_in_load    )   ] )
                
                if not ( T_in_source > total_T_in_load ):
                    Q_max = -Q_max
                
                h_out_source = state_in_source.h - epsilon * Q_max / flowrate_source
                h_out_load = total_h_in_load + epsilon * Q_max / total_flowrate_load
                
                vapor_flowrate = total_flowrate_load * fluid_load.state( h = h_out_load ).Q
                
                it = it + 1
                
                Q_useful = flowrate_load * ( min( [ h_out_load, fluid_load.h_sat_liq ] ) - state_in_load.h )
                Q_actual = total_flowrate_load * ( h_out_load - total_h_in_load )
                Q_waste = Q_actual - Q_useful
                
                if flowrate_mains == vapor_flowrate or abs( flowrate_mains - vapor_flowrate ) / max( [ flowrate_mains, vapor_flowrate ] ) < self._vapor_tolerance:
                    
                    self._vapor_release_convergence = True
                    break
                
                if it == self._max_iterations:
                    self._vapor_release_convergence = False
                    break
                
                if flowrate_mains > 0 and vapor_flowrate == 0:
                    flowrate_mains = 0.5*flowrate_mains
                else:
                    assert h_out_load > fluid_load.h_sat_liq
                    flowrate_mains = Q_waste / ( fluid_load.h_sat_vap - h_mains )
            
            self.outlet_source.state = fluid_source.state( h = h_out_source )
            self.outlet_load.state = fluid_load.state( h = min( [ h_out_load, fluid_load.h_sat_liq ] ) )
            self._useful_power = Q_useful
            self._wasted_power = Q_waste
            self._vapor_flowrate = vapor_flowrate
            self._iterations = it
            return
        
        else:
            
            self._iterations = 1
            self._vapor_release_convergence = True
            self._vapor_flowrate = 0
            self._wasted_power = 0
            
            T_in_load = state_in_load.T
            
            if fluid_source.can_boil and T_in_load >= fluid_source.T_sat:
                raise ValueError(f"HeatExchanger: Inlet load temperature ({ T_in_load } °C) is higher than (or equal to) the source fluid's saturation temperature: { fluid_source.T_sat } °C.")
            
            h_out_source_hyp = fluid_source.state( T = T_in_load ).h
            
            if fluid_load.can_boil and T_in_source >= fluid_load.T_sat:
                
                if hasattr( fluid_load, "cp_ref" ):
                    load_liquid_cp = fluid_load.cp_ref
                else:
                    load_liquid_cp = fluid_load.state( T = fluid_load.T_sat - 1.5 ).cp
                
                h_out_load_hyp = fluid_load.h_sat_liq + load_liquid_cp*(T_in_source - fluid_load.T_sat)
            else:
                h_out_load_hyp = fluid_load.state( T = T_in_source ).h
                
            Q_max = min( [ flowrate_source * abs( h_out_source_hyp - state_in_source.h  ),
                           flowrate_load   * abs( h_out_load_hyp   - state_in_load.h    )   ] )
            
            if not ( T_in_source > T_in_load ):
                Q_max = -Q_max
            
            h_out_source = state_in_source.h - epsilon * Q_max / flowrate_source
            h_out_load = state_in_load.h + epsilon * Q_max / flowrate_load
            
            Q_useful = flowrate_load * (  h_out_load - state_in_load.h )
            
            self.outlet_source.state = fluid_source.state( h = h_out_source )
            self.outlet_load.state = fluid_load.state( h = h_out_load )
            self._useful_power = Q_useful