# -*- coding: utf-8 -*-
"""
Created on Wed Nov  4 21:27:10 2026

@author: Adrian Riebel Brummer
"""

from .base import Device, Outlet
from ..fluids import Fluid
from ..core import _is_integer
import numpy as np
from bisect import bisect

class StorageTank( Device ):
    r"""
    One-dimensional nodal model for a vertical, cylindrical storage tank.
    
    This class models sensible heat storage tanks with a liquid storage medium.
    
    The tank is discretized by dividing its volume into
    vertically-stacked equally-sized parts, known as "nodes".
    
    This is a computationally cheap way of modeling stratified tanks, i.e.,
    tanks in which there is a noticeable temperature difference between the top
    part and the bottom part, with the top part being hotter.
    
    The main energy balance calculation method
    is based on an analytical model presented by Newton in 1995 [1]_, which
    has been featured in simulation programs such as `TRNSYS <https://www.trnsys.com/>`_.
    
    This class also features the model known as "Advanced Flowrate Distribution",
    presented by Saloux and Candanedo in 2019 [2]_.
    
    The tank can have as many inlets and outlets as the user requires.
    The inlets and outlets are **always** organized in pairs.
    The flow leaving the tank through an outlet port is always equal
    to the flow entering the tank through the inlet port of the same inlet/outlet pair.
    
    References
    ----------
    .. [1] Newton, Brian J., "Modeling of Solar Storage Tanks,"
       Master Thesis, *University of Wisconsin-Madison*
       https://minds.wisc.edu/items/12af0289-60e9-436a-9c26-30bb04d2a228
    .. [2] E. Saloux, J.A. Candanedo. "Modelling stratified thermal energy storage tanks using an advanced flowrate distribution of the received flow,"
       *Applied Energy*, Volume 241, pages 34-45, 1 May 2019. https://doi.org/10.1016/j.apenergy.2019.02.075
    
    **Only two of the first four parameters must be
    provided to define the shape and size of the tank.**
    
    Parameters
    ----------
    volume : float, optional
        Internal volume of the tank, in m3.
        If provided, one and only one of
        the other parameters `aspect_ratio`, `diameter`,
        and `height` must also be provided.
    
    aspect_ratio : float, optional
        Aspect ratio of the tank; i.e., the ratio between the height and the diameter.
        If provided, one and only one of the other
        parameters `volume`, `diameter`, and `height` must also be provided.
    
    diameter : float, optional
        Internal diameter of the tank, in m.
        If provided, one and only one of the other parameters `volume`,
        `aspect_ratio`, and `height` must also be provided.
    
    height : float, optional
        Internal height of the tank, in m.
        If provided, one and only one of the other parameters `volume`,
        `aspect_ratio`, and `diameter` must also be provided.
        
    stored_fluid : :doc:`Fluid </fluids/fluid_class>`
        Fluid stored inside the tank.
    
    loss_coeff : float, optional
        Thermal loss coefficient of the tank (W/m2 K). If provided,
        this value replaces the other parameters `top_loss_coeff`,
        `edge_loss_coeff`, and `bottom_loss_coeff`, only if they are not provided.
    
    top_loss_coeff : float, optional
        Thermal loss coefficient at the top face of the tank (W/m2 K).
        If not provided, this value gets replaced by `loss_coeff`.
        If that parameter is not provided either, it defaults to 1 W/m2 K.
    
    edge_loss_coeff : float, optional
        Thermal loss coefficient at the lateral wall of the tank (W/m2 K).
        If not provided, this value gets replaced by `loss_coeff`.
        If that parameter is not provided either, it defaults to 1 W/m2 K.
    
    bottom_loss_coeff : float, optional
        Thermal loss coefficient at the bottom face of the tank (W/m2 K).
        If not provided, this value gets replaced by `loss_coeff`.
        If that parameter is not provided either, it defaults to 1 W/m2 K.
    
    n_nodes : int, optional
        Number of nodes of the tank. If not provided, it defaults to 8.
    
    io_relative_heights : list of pairs, optional
        Object specifying the positions of the inlet- and outlet ports of the tank.
        See :ref:`Setting the positions of the inlet/outlet ports <inlet_outlet_ports_definition>` for
        more details on the format of this parameter.
    
    initial_temperature : float or list of float
        Initial temperature or temperatures of the tank (°C). This parameter
        can be a single value or a list of values.
        In the former case, all nodes are initialized with the same temperature.
        In the latter case, the length of the list has to be equal to `n_nodes`.
        The first value of the list corresponds to the top node of the tank;
        the last value corresponds to the bottom node. If not provided,
        it defaults to `20`.
    
    inlet_mode : str, optional
        String specifying how the flows that enter the tank through its
        inlets ports are modeled. Allowed
        values: `"fixed_inlets"`, `"temperature_seeking"`, `"AFD"`.
        See :ref:`Inlet flow modeling <inlet_flow_modeling>` for more details on what
        each value means. If not provided, it defaults to `"fixed_inlets"`.
    
    flow_alloc_coeff : float, optional
        The "flowrate allocation coefficient", represented as
        :math:`\alpha` in the paper of Saloux and Candanedo [2]_,
        is an essential parameter for their modelling method. Range: `-inf` to `1`.
        This parameter is only taken into account if `inlet_mode` is set to `"AFD"`.
        If not provided, it defaults to `-0.5`.
    
    internal_tolerance : float, optional
        Maximum temperature discrepancy (°C) allowed between consecutive **internal**
        iterations of the model so that convergence is achieved.
        Valid range: `1e-8` to `1e-1`. If not specified, it defaults to `1e-4`.
    
    max_iterations : int, optional
        Maximum number of **internal** iterations of the model allowed before
        forcing the computation to stop. Valid range: `3` to `300`.
        If not specified, it defaults to `30`.
        
    Attributes
    ----------
    outlet_1, outlet_2, ... : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing the outlet ports of the storage tank.
        The total number of outlets depends on the number
        of inlet/outlet pairs set by the user.
        
    inlet_1, inlet_2, ... : :ref:`Outlet <class_outlet>`
        Instances of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing outlets other devices from which the
        `StorageTank` instance takes its inputs. They must be set with the
        method `StorageTank.set_connections`.
    
    stored_fluid : :doc:`Fluid </fluids/fluid_class>`
        Object that models the fluid stored by the tank.
    
    n_nodes : int
        Number of nodes into which the tank is discretized.
    
    volume : float
        Internal volume of the tank (m3).
    
    aspect_ratio : float
        Aspect ratio of the tank; i.e.,
        the ratio between the height and the diameter.
        
    height : float
        Internal height of the tank (m).
    
    diameter : float
        Internal diameter of the tank (m).
    
    internal_tolerance : float
        Discrepancy between the temperatures (°C) computed for each node of the
        tank in consecutive **internal** iterations of the tank model,
        so that the iterations are terminated because convergence has been
        achieved.
        
    io_relative_heights : list of pairs
        List of pairs with values in the range 0 - 1
        defining the heights, with respect to the tank,
        where the inlet and outlet ports are located.
        See :ref:`Setting the positions of the inlet/outlet ports <inlet_outlet_ports_definition>`.
        This attribute can be specified at initialization
        (parameter with the same name) and also thereafter.
        
    io_nodes : list of pair
        List of pairs with integer values
        defining the node numbers where the inlet and
        outlet ports are located. It has a format
        similar to that of `io_relative_heights`,
        but the numbers specify the node numbers,
        where `1` corresponds to the top node of the tank,
        and `n_nodes` corresponds to the bottom
        node. This attribute cannot be defined directly.
        It gets computed internally from
        `io_relative_heights`, and
        gets modified when that attribute,
        or `n_nodes`, is modified.
        
    io_positions_defined : bool
        Boolean value stating whether the positions of the inlet- and
        outlet ports have already been established, either at initialization
        or through the attribute `io_relative_heights`.
        
    Attributes updated by compute_outputs
    -------------------------------------
    convergence : bool
        Boolean value stating whether convergence was achieved
        when computing the tank's outputs. See the attribute `convergence`
        in the :doc:`documentation of the Device base class
        </devices/device_class>`.
    
    dE : float
        Net energy change of the fluid stored inside the tank from
        the beginning to the end of the time step (J).
    
    Q_loss : float
        Heat loss rate to the environment (W).
    
    internal_convergence : bool
        Boolean value stating whether convergence was achieved
        for the internal energy balance of the tank when computing the
        tank's outputs.
    
    iterations : int
        Number of internal iterations carried out when computing the tank's
        outputs.
    
    Attributes updated by update_state
    ----------------------------------
    top_temp : float
        Temperature of tank's top node (°C)
        at the beginning of the time step.
        It is equal to the maximum
        temperature inside the tank.
    
    bottom_temp : float
        Temperature of tank's bottom node (°C)
        at the beginning of the time step.
        It is equal to the minimum
        temperature inside the tank.
    
    Methods
    -------
    compute_outputs
        Method to compute the outputs of the `StorageTank` instance.
        Besides the flow conditions in the tank's :ref:`outlets <class_outlet>`,
        the attributes listed in the section **"Attributes updated by
        compute_outputs"** are controlled by this method.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_connections
        Establish the devices to which the tank is connected.
        Expected keyword argument are `inlet_1`, `inlet_2`, ... up
        to the number of inlet/outlet pairs of the tank.
        See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria of the
        `StorageTank` instance in the context of a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    update_state
        Method that updates the temperature of the tank's nodes.
        The attributes listed in the section **"Attributes updated by
        update_state"** are controlled by this method.
        See :doc:`Device.update_state </devices/device_methods/update_state>`
        for more details.
    
    """
    def __init__( self, *,
                  volume = None,
                  aspect_ratio = None,
                  diameter = None,
                  height = None,
                  stored_fluid,
                  loss_coeff = None,
                  top_loss_coeff = None,
                  edge_loss_coeff = None,
                  bottom_loss_coeff = None,
                  n_nodes = None,
                  io_relative_heights = None,
                  initial_temperature = None,
                  inlet_mode = None,
                  flow_alloc_coeff = None,
                  internal_tolerance = None,
                  max_iterations = None ):
        
        # Compute geometry
        volume = self._validate_argument( "volume", volume )
        aspect_ratio = self._validate_argument( "aspect_ratio", aspect_ratio )
        diameter = self._validate_argument( "diameter", diameter )
        height = self._validate_argument( "height", height )
        
        # Original geometry is stored to reset the tank to its initial conditions
        self._original_geometry = {
            
            "volume" : volume,
            "aspect_ratio" : aspect_ratio,
            "diameter" : diameter,
            "height" : height,
            
            }
        
        self._volume, self._aspect_ratio, self._diameter, self._height =  self._compute_geometry( volume, aspect_ratio, diameter, height )
        
        if stored_fluid is None:
            raise TypeError("StorageTank: Argument 'stored_fluid' cannot be None.")
        
        self._stored_fluid = self._validate_argument("stored_fluid", stored_fluid)
        
        # Define loss coefficients
        if top_loss_coeff is not None:
            self._top_loss_coeff = self._validate_argument("top_loss_coeff", top_loss_coeff)
        elif loss_coeff is not None:
            self._top_loss_coeff = self._validate_argument("loss_coeff", loss_coeff)
        else:
            self._top_loss_coeff = 1
            
        if edge_loss_coeff is not None:
            self._edge_loss_coeff = self._validate_argument("edge_loss_coeff", edge_loss_coeff)
        elif loss_coeff is not None:
            self._edge_loss_coeff = self._validate_argument("loss_coeff", loss_coeff)
        else:
            self._edge_loss_coeff = 1
            
        if bottom_loss_coeff is not None:
            self._bottom_loss_coeff = self._validate_argument("bottom_loss_coeff", bottom_loss_coeff)
        elif loss_coeff is not None:
            self._bottom_loss_coeff = self._validate_argument("loss_coeff", loss_coeff)
        else:
            self._bottom_loss_coeff = 1
        
        # Define number of nodes
        if n_nodes is not None:
            self._n_nodes = self._validate_argument("n_nodes", n_nodes)
        elif type( initial_temperature ) is list or isinstance(initial_temperature, np.ndarray):
            self._n_nodes = len( initial_temperature )
        else:
            self._n_nodes = 8
        
        # Define inlet/outlet positions
        if io_relative_heights is not None:
            self.io_relative_heights = self._validate_argument( "io_relative_heights", io_relative_heights )
        
        # Set current temperature of the tank
        if initial_temperature is None:
            self._initial_temperatures = [ 20 ]*self._n_nodes
        else:
            self._initial_temperatures = self._validate_argument( "initial_temperature", initial_temperature )
        
        self._node_temperatures = self._initial_temperatures.copy()
        
        # Set inlet mode
        if inlet_mode is None:
            self._inlet_mode = 'fixed_inlets'
        else:
            self._inlet_mode = self._validate_argument("inlet_mode", inlet_mode)
            
        if self._inlet_mode == 'AFD':
            if flow_alloc_coeff is None:
                self._alpha = -0.5
            else:
                self._alpha = self._validate_argument( "flow_alloc_coeff", flow_alloc_coeff )
        else:
            self._alpha = None
        
        # Set internal tolerance
        if internal_tolerance is None:
            self._internal_tolerance = 1e-4
        else:
            self._internal_tolerance = self._validate_argument( "internal_tolerance", internal_tolerance )
        
        # Set maximum internal interations
        if max_iterations is None:
            self._max_iterations = 30
        else:
            self._max_iterations = self._validate_argument( "max_iterations", max_iterations )
            
        if self._stored_fluid.cp_ref is None:
            raise AttributeError("StorageTank: stored_fluid does not have reference properties. Parameter 'T_ref' must be provided when initializing the 'Fluid' instance.")
        
        self._fluid_cp = self._stored_fluid.cp_ref
        self._fluid_thermal_conductivity = self._stored_fluid.k_ref
        self._fluid_density = self._stored_fluid.D_ref
        
        node_mass = self._fluid_density * self._volume / self._n_nodes
        self._node_thermal_capacity = node_mass * self._fluid_cp
        self._cross_area = float( np.pi * self._diameter**2 / 4 )
        self._node_height = self._height / self._n_nodes
        self._nodal_edge_area = float( np.pi * self._diameter * self._node_height )
        
    @property
    def stored_fluid(self):
        """
        Instance of the class sercpy.fluids.Fluid,
        which models the fluid stored by the tank.
        """
        return self._stored_fluid
    
    @property
    def n_nodes(self):
        "Number of nodes into which the tank is discretized."
        return self._n_nodes
    
    @property
    def volume(self):
        "Internal volume of the tank (m3)."
        return self._volume
    
    @property
    def aspect_ratio(self):
        """
        Aspect ratio of the tank; i.e.,
        the ratio between the height and the diameter.
        """
        return self._aspect_ratio
    
    @property
    def height(self):
        "Internal height of the tank (m)."
        return self._height
    
    @property
    def diameter(self):
        "Internal diameter of the tank (m)."
        return self._diameter
    
    @property
    def top_temp(self):
        """
        Temperature of tank's top node (°C) at the beginning
        of the time step. It is equal to the maximum temperature
        inside the tank. The value of this attribute gets updated
        when the method StorageTank.update_temperatures
        is called (NOT with StorageTank.compute_outputs).
        """
        return self._node_temperatures[ 0 ]
    
    @property
    def bottom_temp(self):
        """
        Temperature of tank's bottom node (°C) at the
        beginning of the time step. It is equal to the
        minimum temperature inside the tank. The value
        of this attribute gets updated when the method
        StorageTank.update_temperatures is called
        (NOT with StorageTank.compute_outputs).
        """
        return self._node_temperatures[ self._n_nodes - 1 ]
    
    @property
    def dE(self):
        """
        Energy change of the fluid stored inside
        the tank during the last time step computed (J).
        This attribute gets updated every time the method
        'StorageTank.compute_outputs' is called.
        """
        if not hasattr( self, "_dE" ):
            raise AttributeError("StorageTank: Attribute 'dE' has not been computed yet. This attribute is computed when the method 'StorageTank.compute_outputs' is called.")
        return self._dE
    
    @property
    def Q_loss(self):
        """
        Heat loss rate to the vironment during the
        last time step computed (W). This attribute
        gets updated every time the method
        'StorageTank.compute_outputs' is called.
        """
        if not hasattr( self, "_Q_loss" ):
            raise AttributeError("StorageTank: Attribute 'Q_loss' has not been computed yet. This attribute is computed when the method 'StorageTank.compute_outputs' is called.")
        return self._Q_loss
    
    @property
    def internal_convergence(self):
        """
        Boolean value stating whether convergence
        was achieved for the internal energy balance
        of the storage tank. This attribute gets
        updated every time the method
        'StorageTank.compute_outputs' is called.
        """
        if not hasattr( self, "_internal_convergence" ):
            raise AttributeError("StorageTank: Attribute 'internal_convergence' has not been computed yet. This attribute is computed when the method 'StorageTank.compute_outputs' is called.")
        return self._internal_convergence
    
    @property
    def iterations(self):
        """
        Number of internal iterations
        performed the last time the method
        StorageTank.compute_outputs was called.
        """
        if not hasattr( self, "_iterations" ):
            raise AttributeError("StorageTank: Attribute 'iterations' has not been computed yet. This attribute is computed when the method 'StorageTank.compute_outputs' is called.")
        return self._iterations
    
    @property
    def io_positions_defined(self):
        """
        Boolean value stating whether
        the positions of the inlet- and
        outlet ports have
        already been established.
        """
        return hasattr( self, "_n_io_pairs" )
    
    @n_nodes.setter
    def n_nodes(self, value):
        "Number of nodes into which the tank is discretized."
        if not _is_integer( value ):
            raise ValueError("StorageTank: 'n_nodes' must be an integer value.")
        if value == self._n_nodes:
            return
        if not value >= 1:
            raise ValueError("StorageTank: 'n_nodes' must be >= 1.")
        self._n_nodes = int( value )
        node_mass = self._fluid_density * self._volume / self._n_nodes
        self._node_thermal_capacity = node_mass * self._fluid_cp
        self._node_height = self._height / self._n_nodes
        self._nodal_edge_area = float( np.pi * self._diameter * self._node_height )
        self._node_temperatures = self._compute_node_temps( self._node_temperatures, self._n_nodes )
        if hasattr( self, "_new_temperatures" ):
            self._new_temperatures = self._compute_node_temps( self._new_temperatures, self._n_nodes )
        if hasattr( self, "_io_relative_heights" ):
            self._io_nodes_from_relative_heights()
    
    @property
    def io_relative_heights(self):
        """
        List of pairs with values in the range 0 - 1
        defining the heights, with respect to the tank,
        where the inlet and outlet ports are located.
        See :ref:`Setting the positions of the inlet/outlet ports <inlet_outlet_ports_definition>`.
        This attribute can be specified at initialization
        (parameter with the same name) and also thereafter.
        """
        if not hasattr( self, "_io_relative_heights" ):
            raise AttributeError( "StorageTank: Attribute 'io_relative_heights' has not been assigned." )
        return self._io_relative_heights
    
    @io_relative_heights.setter
    def io_relative_heights(self, value):
        """
        List of pairs with values in the range 0 - 1
        defining the heights, with respect to the tank,
        where the inlet and outlet ports are located.
        See :ref:`Setting the positions of the inlet/outlet ports <inlet_outlet_ports_definition>`.
        This attribute can be specified at initialization
        (parameter with the same name) and also thereafter.
        """
        if value is None:
            raise TypeError("StorageTank: io_relative_heights cannot be None.")
        
        value = self._validate_argument("io_relative_heights", value)
        
        if hasattr( self, "_n_io_pairs" ):
            if len( value ) != self._n_io_pairs:
                raise AttributeError("StorageTank: Number of inlet/outlet pairs cannot be modified. Port positions can.")
        else:
            self._n_io_pairs = len( value )
            for i in range( self._n_io_pairs ):
                new_outlet = Outlet()
                new_outlet.flowrate = 0
                new_outlet.state = self._stored_fluid.state( T = 40 )
                setattr( self , "outlet_" + str( i + 1 ) , new_outlet )
        
        self._io_relative_heights = value
        self._io_nodes_from_relative_heights()
        
    @property
    def io_nodes(self):
        """
        List of pairs with integer values
        defining the node numbers where the inlet and
        outlet ports are located. It has a format
        similar to that of `io_relative_heights`,
        but the numbers specify the node numbers,
        where `1` corresponds to the top node of the tank,
        and `n_nodes` corresponds to the bottom
        node. This attribute cannot be defined directly.
        It gets computed internally from
        `io_relative_heights`, and
        gets modified when that attribute,
        or `n_nodes` is modified.
        """
        if not hasattr( self, "_io_relative_heights" ):
            raise AttributeError( "StorageTank: Attribute 'io_nodes' has not been defined. This must be done indirectly through the attribute 'io_relative_heights'." )
        return [ ( self._inlet_nodes[i] + 1 , self._outlet_nodes[i] + 1 ) for i in range(len(self._inlet_nodes)) ]
    
    @io_nodes.setter
    def io_nodes(self, value):
        """
        List of pairs with integer values
        defining the node numbers where the inlet and
        outlet ports are located. It has a format
        similar to that of `io_relative_heights`,
        but the numbers specify the node numbers,
        where `1` corresponds to the top node of the tank,
        and `n_nodes` corresponds to the bottom
        node. This attribute cannot be defined directly.
        It gets computed internally from
        `io_relative_heights`, and
        gets modified when that attribute,
        or `n_nodes` is modified.
        """
        raise AttributeError( "StorageTank: Attribute 'io_nodes' cannot be set directly. This must be done through the attribute 'io_relative_heights'." )
    
    @property
    def internal_tolerance(self):
        return self._internal_tolerance
    
    @internal_tolerance.setter
    def internal_tolerance(self, value):
        if value is None:
            raise TypeError("StorageTank: Attribute 'internal_tolerance' cannot be None.")
        self._internal_tolerance = self._validate_argument("internal_tolerance", value)
        
    def reset( self ):
        """
        Method that returns the tank model to the initial temperature
        set at initialization.
        
        If the number of nodes of the tank has been modified, the
        initial temperature values are adjusted to the new number of nodes
        in order to keep the internal energy of the tank's fluid.
        
        If the volume of the tank has been modified, the same process is carried
        out, but the internal energy is not kept because the amount of fluid
        inside the tank has changed.

        Returns
        -------
        None.

        """
        
        self._node_temperatures = self._compute_node_temps( self._initial_temperatures, self._n_nodes )
        if hasattr(self, "_new_temperatures"):
            delattr(self, "_new_temperatures")
    
    @staticmethod
    def _compute_node_temps( temps_list, n_nodes ):
        """
        Private method that computes a list of node temperatures
        for a number of nodes different from the ones whose temperatures
        are stored in the list `temps_list`, while keeping the
        internal energy of the tank.
        
        It is assumed that the specific heat capacity of the stored fluid
        is constant with respect to temperature.
        
        For instance, if `temps_list` is [ 20, 30, 40, 50 ] and n_nodes is 2,
        the returned list is [ 25, 45 ].
        
        Parameters
        ----------
        temps_list : list of float
            List of node temperatures.
        
        n_nodes : int
            New number of nodes whose temperatures will be computed from
            `temps_list`.
        
        Returns
        -------
        temps_list_new : list of float
            List of node temperatures with length equal to n_nodes.
        
        """
        
        if len( temps_list ) == n_nodes:
            return temps_list.copy()
        
        n_nodes_old = len( temps_list )
        node_interfaces_old = np.linspace( 0, 1, n_nodes_old + 1 ).astype(float).tolist()
        
        def T_func( x, node_temperatures_old ):
            assert x >= 0 and x <= 1
            if x == 0:
                return node_temperatures_old[ 0 ]
            if x == 1:
                return node_temperatures_old[ -1 ]
            index = bisect( node_interfaces_old, x ) - 1
            return node_temperatures_old[ index ]
        
        def integrate_function( a, b, node_temperatures_old ):
            assert a >= 0 and a <= 1
            assert b >= 0 and b <= 1
            assert b >= a
            if b == a:
                return 0
            current_position = a
            integral = 0
            while True:
                interface_between = False
                for interface in node_interfaces_old:
                    if interface > current_position and interface < b:
                        next_position = interface
                        interface_between = True
                        integral = integral + T_func( ( current_position + interface )/2, node_temperatures_old )*( interface - current_position )
                        break
                if not interface_between:
                    integral = integral + T_func( ( current_position + b )/2, node_temperatures_old )*( b - current_position )
                    break
                current_position = next_position
            integral = integral/( b - a )
            return integral
        
        node_interfaces_new = np.linspace( 0, 1, n_nodes + 1 ).astype(float).tolist()
        
        temps_list_new = []
        for i in range( len( node_interfaces_new ) - 1 ):
            temps_list_new.append( integrate_function( node_interfaces_new[ i ] , node_interfaces_new[ i + 1 ], temps_list ) )
        
        assert len( temps_list_new ) == n_nodes
        
        return temps_list_new
    
    def change_geometry( self, *, 
                         volume = None,
                         aspect_ratio = None,
                         diameter = None,
                         height = None,
                         keep_constant = None ):
        """
        Change the size and/or shape of the tank.
        
        This method has two ways of being used:
            
            1. Redefining the shape and size of the tank from scratch by specifying two of the first four parameters.
            2. Redefining the shape or size of the tank while keeping one of the other features constant (e.g. volume, diameter, etc.). In this case, one of the first four parameters **and** `keep_constant` must be specified.
        
        The user must keep in mind that, if the volume of the tank is modified (either directly or indirectly), its internal energy will change in proportion to the new amount of fluid stored.
        
        **At most two of the first four parameters must be specified**.
        
        Parameters
        ----------
        volume : float, optional
            New volume of the tank, in m3.
        
        aspect_ratio : float, optional
            New aspect ratio of the tank, i.e.,
            the ratio between its height and its diameter.
        
        diameter : float, optional
            New diameter of the tank, in m.
        
        height : float, optional
            New height of the tank, in m.
        
        keep_constant : str, optional
            String specifying which feature of the storage tank
            will be kept constant. Allowed values: `"volume"`,
            `"aspect_ratio"`, `"diameter"`, `"height"`.
        
        Returns
        -------
        None.
        
        """
        
        volume = self._validate_argument("volume", volume)
        aspect_ratio = self._validate_argument("aspect_ratio", aspect_ratio)
        diameter = self._validate_argument("diameter", diameter)
        height = self._validate_argument("height", height)
        
        parameters_to_change = sum( [ variable is not None for variable in [ volume, aspect_ratio, diameter, height ] ] )
        
        if not parameters_to_change in [ 1,2 ]:
            raise ValueError("StorageTank.change_geometry: One or two of the following parameters must be provided: 'volume', 'aspect_ratio', 'diameter', 'height'.")

        if parameters_to_change == 2 and keep_constant is not None:
            raise ValueError("StorageTank.change_geometry: Parameter 'keep_constant' must not be provided when two other parameters are specified.")

        if parameters_to_change == 1:
        
            if not keep_constant in [ 'volume', 'aspect_ratio', 'diameter', 'height' ]:
                raise ValueError("StorageTank.change_geometry: Parameter 'keep_constant' must be one of the following strings: 'volume', 'aspect_ratio', 'diameter', 'height'.")
            
            if keep_constant == 'volume':
                if volume is not None:
                    raise ValueError("StorageTank.change_geometry: Parameter 'keep_constant' cannot be the same as the parameter to change.")
                volume = self._volume
            if keep_constant == 'aspect_ratio':
                if aspect_ratio is not None:
                    raise ValueError("StorageTank.change_geometry: Parameter 'keep_constant' cannot be the same as the parameter to change.")
                aspect_ratio = self._aspect_ratio
            if keep_constant == 'diameter':
                if diameter is not None:
                    raise ValueError("StorageTank.change_geometry: Parameter 'keep_constant' cannot be the same as the parameter to change.")
                diameter = self._diameter
            if keep_constant == 'height':
                if height is not None:
                    raise ValueError("StorageTank.change_geometry: Parameter 'keep_constant' cannot be the same as the parameter to change.")
                height = self._height
        
        self._volume, self._aspect_ratio, self._diameter, self._height =  self._compute_geometry( volume, aspect_ratio, diameter, height )
        
        node_mass = self._fluid_density * self._volume / self._n_nodes
        self._node_thermal_capacity = node_mass * self._fluid_cp
        self._cross_area = float( np.pi * self._diameter**2 / 4 )
        self._node_height = self._height / self._n_nodes
        self._nodal_edge_area = float( np.pi * self._diameter * self._node_height )
    
    def _io_nodes_from_relative_heights( self ):
        """
        Private method to determine the nodes where the inlet and outlet ports
        are located based on the object `io_relative_heights`.
        
        This method sets the private attributes of the StorageTank
        instance: "_inlet_nodes" and  "_outlet_nodes",
        which are lists indicating the number of the node where the inlets and
        outlets are located. 0 corresponds to the top
        node; _n_nodes - 1 corresponds to the bottom node.
        
        Returns
        -------
        None.
        
        """
        
        if not hasattr( self, "_n_nodes" ):
            raise AttributeError("Storagetank._io_nodes_from_relative_heights: Attribute 'n_nodes' is not defined.")
        if not hasattr( self, "_io_relative_heights" ):
            raise AttributeError("Storagetank._io_nodes_from_relative_heights: Attribute 'io_relative_heights' is not defined.")
        
        node_interfaces_rel_heigths = [ i/self._n_nodes for i in range( self._n_nodes ) ]
        
        inlet_nodes_inv = [ bisect( node_interfaces_rel_heigths, pair[ 0 ] ) - 1 for pair in self._io_relative_heights ]
        outlet_nodes_inv = [ bisect( node_interfaces_rel_heigths, pair[ 1 ] ) - 1 for pair in self._io_relative_heights ]
        
        self._inlet_nodes = [ self._n_nodes - 1 - node for node in inlet_nodes_inv ]
        self._outlet_nodes = [ self._n_nodes - 1 - node for node in outlet_nodes_inv ]
    
    @staticmethod
    def _compute_geometry( volume, aspect_ratio, diameter, height ):
        """
        Private, static method that
        computes all geometric features of the
        tank (volume, aspect_ratio,
        diameter, height) from two of them.
        
        Two and only two of the parameters
        of this method must be provided.

        Parameters
        ----------
        volume : float, optional
            Volume of the tank, in m3.
        aspect_ratio : float, optional
            Ratio between the height of the tank and its diameter.
        diameter : float, optional
            Diameter of the tank, in m.
        height : float, optional
            Height of the tank, in m.

        Raises
        ------
        ValueError
            If the aspect ratio is not within
            the allowed range: 0.2 - 5. This error
            is raised both when the aspect
            ratio is directly specified by the user and
            when it must be determined from two other parameters.

        Returns
        -------
        volume : float, optional
            Volume of the tank, in m3.
        
        aspect_ratio : float, optional
            Ratio between the height
            of the tank and its diameter.
        
        diameter : float, optional
            Diameter of the tank, in m.
        
        height : float, optional
            Height of the tank, in m.

        """
        
        if sum([ variable is not None for variable in [ volume, aspect_ratio, diameter, height ] ]) != 2:
            raise ValueError("StorageTank: Two and only two of the parameters 'volume','aspect_ratio', 'diameter', and 'height' must be provided.")
        
        if volume is not None and aspect_ratio is not None:
            diameter = float( ( 4*volume / ( np.pi * aspect_ratio ) ) ** ( 1/3 ) )
            height = aspect_ratio * diameter
        
        elif volume is not None and diameter is not None:
            aspect_ratio = float( 4 * volume / ( np.pi * diameter**3 ) )
            height = aspect_ratio * diameter
        
        elif volume is not None and height is not None:
            aspect_ratio = float( ( np.pi * height**3  / ( 4 * volume ) ) ** ( 1/2 ) )
            diameter = height / aspect_ratio
        
        elif aspect_ratio is not None and diameter is not None:
            height = aspect_ratio * diameter
            volume = float( np.pi * diameter**2 * height / 4 )
        
        elif aspect_ratio is not None and height is not None:
            diameter = height / aspect_ratio
            volume = float( np.pi * diameter**2 * height / 4 )
        
        elif diameter is not None and height is not None:
            volume = float( np.pi * diameter**2 * height / 4 )
            aspect_ratio = height / diameter
        
        else:
            raise ValueError("StorageTank: No combination of parameters could be found to determine the geometry of the tank.")
        
        if not ( aspect_ratio >=  0.2 and aspect_ratio <= 5 ):
            raise ValueError(f"StorageTank: Aspect ratio of the tank is {aspect_ratio}. This is out of the allowed range: 0.2 - 5.")
        
        return volume, aspect_ratio, diameter, height
    
    def _validate_argument( self, parameter_name, value ):
        """
        Private method to confirm
        that a certain argument provided by
        the user matches the expected type
        and other restrictions such as
        range, in the case of numeric values.
        
        In some cases, this method modifies
        the argument so that it
        matches the expected format.
        
        Parameters
        ----------
        parameter_name : str
            Name to identify the parameter.
        
        value : any
            Parameter value.
        
        Raises
        ------
        ValueError
            Any discrepancy between the expected value and the value provided.
        
        Returns
        -------
        value : any
            Processed value. In most cases, the value returned is the same as the input.
        
        """
        
        if type(parameter_name) is not str:
            raise TypeError("StorageTank._validate_argument: Parameter 'parameter_name' must be a string.")
            
        if value is None:
            return None
        
        if parameter_name in [
                
                "volume",
                "aspect_ratio",
                "diameter",
                "height",
                "loss_coeff",
                "top_loss_coeff",
                "edge_loss_coeff",
                "bottom_loss_coeff",
                
                ]:
            
            try:
                value = float( value )
            except:
                raise TypeError(f"StorageTank: '{parameter_name}' must be convertible to type 'float'.")
            if value <= 0:
                raise ValueError(f"StorageTank: '{parameter_name}' must larger than zero.")
                
        if parameter_name == 'n_nodes':
            
            if not _is_integer( value ):
                raise TypeError("StorageTank: 'n_nodes' must be an integer value.")
            value = int( value )
                
                
            if not value >= 1:
                raise ValueError("StorageTank: 'n_nodes' must be >= 1.")
            
        if parameter_name ==  "io_relative_heights":
            
            try:
                value = [ list( v ) for v in value ]
            except:
                raise ValueError("StorageTank: Parameter 'io_relative_heights' does not match the expected format: [ [ input_height_1, output_height_1 ], [ input_height_2, output_height_2 ], ... ].")
            
            if not ( all([ len( v ) == 2 for v in value ]) ):
                raise ValueError("StorageTank: Parameter 'io_relative_heights' does not match the expected format: [ [ input_height_1, output_height_1 ], [ input_height_2, output_height_2 ], ... ].")
            
            try:
                value = [ [ float( v[0] ), float( v[1] ) ] for v in value ]
            except:
                raise ValueError("StorageTank: The numeric values of 'io_relative_heights' must be numeric (convertible to float).")
            
            if not all( [ v[0] >= 0 and v[0] <= 1 and v[1] >= 0 and v[1] <= 1 for v in value ] ):
                raise ValueError("StorageTank: The numeric values of 'io_relative_heights' must be in the range 0 <= relative_height <= 1.")
        
        if parameter_name == "stored_fluid":
            
            if not isinstance( value, Fluid ):
                raise TypeError( "StorageTank: stored_fluid must be an instance of sercpy.fluids.Fluid." )
                
        if parameter_name == "initial_temperature":
            
            try:
                value_2 = float( value )
                value_2 = [ value_2 ]*self._n_nodes
                value = value_2
            except TypeError:
                try:
                    value = [ float(v) for v in value ]
                except:
                    raise ValueError( "StorageTank: Parameter 'initial_temperature' must be a single numeric value or a list of numeric values. In the latter case, its length must be equal to n_nodes." )
                if not ( len( value ) == self._n_nodes ):
                    raise ValueError( "StorageTank: Parameter 'initial_temperature' must be a single numeric value or a list of numeric values. In the latter case, its length must be equal to n_nodes." )
                
        if parameter_name == "inlet_mode":
            
            try:
                value = str(value)
            except:
                raise ValueError( "StorageTank: Parameter 'inlet_mode' must be a string." )
                
            if not value in [ "fixed_inlets", "temperature_seeking", "AFD" ]:
                raise ValueError( "StorageTank: Parameter 'inlet_mode' must be one of the strings: 'fixed_inlets', 'temperature_seeking' or 'AFD'." )
                
        if parameter_name == "flow_alloc_coeff":
            
            try:
                value = float(value)
            except:
                raise ValueError("StorageTank: Parameter 'flow_alloc_coeff' must be convertible to type 'float'.")
            
            value = min( [ value, 1 ] )
            
        if parameter_name == "internal_tolerance":
            try:
                value = float( value )
            except:
                raise TypeError("StorageTank: Parameter 'internal_tolerance' must be convertible to type 'float'.")
            
            if not ( value >= 1e-8 and value <= 1e-1 ):
                raise ValueError("StorageTank: Parameter 'internal_tolerance' must be in the range 1e-8 - 1e-1.")
        
        if parameter_name == "max_iterations":
            if not _is_integer( value ):
                raise TypeError("StorageTank: Parameter 'max_iterations' must be an integer value.")
            value = int( value )
            
            if not ( value >= 3 and value <= 300 ):
                raise ValueError("StorageTank: Parameter 'max_iterations' must be in the range 3 <= max_iterations <= 300.")
        
        return value
        
    def _set_inlet_flows(self, inlet_flowrates, inlet_temps):
        """
        Private method to compute the
        flow that enters each node
        of the tank from each inlet port.
        
        This method returns a list
        of lists of flowrates,
        with the format:
            
            [ [ inlet_1_node_1, inlet_1_node_2, inlet_1_node_3, ... inlet_1_node_n ],
              [ inlet_2_node_1, inlet_2_node_2, inlet_2_node_3, ... inlet_2_node_n ],
              
              .................
              
              [ inlet_m_node_1, inlet_m_node_2, inlet_m_node_3, ... inlet_m_node_n ] ]
            
        where n is the number of nodes
        of the tank and m is the
        number of inlet ports.
        
        Regarding the nodes, 1 corresponds to
        the top node of the tank, whereas
        n corresponds to the bottom node.
        
        The values inside the lists correspond
        to the flowrates (in kg/s) that
        enter each node from each inlet.

        Parameters
        ----------
        inlet_flowrates : list of float
            Flowrate entering the tank
            through each inlet port (kg/s).
            The length of this list is equal
            to the number of inlet ports of the tank.
        
        inlet_temps : list of float
            Temperatures of the flows
            entering the tank through each inlet
            port (kg/s). The length of this
            list is equal to the number
            of inlet ports of the tank.

        Returns
        -------
        list of lists of float
            See description above for details on the format.
        
        """
        assert len( inlet_flowrates ) == len( self._inlet_nodes ) and len( inlet_flowrates ) == len( inlet_temps )
        
        if self._n_nodes == 1:
            return [ [ inlet_flowrate ] for inlet_flowrate in inlet_flowrates ]
        
        distributions_list = [  ]
        
        if self._inlet_mode == 'fixed_inlets':
            
            for i, inlet_node in enumerate( self._inlet_nodes ):
                distributions_list.append( [ inlet_flowrates[ i ]*( node == inlet_node ) for node in range( self._n_nodes ) ] )
                
            return distributions_list
            
        virtual_ports = []
        
        for inlet_index in range( len( self._inlet_nodes ) ):
            inlet_temp = inlet_temps[ inlet_index ]
            inlet_node = self._inlet_nodes[ inlet_index ]
            
            if inlet_temp == self._node_temperatures[ inlet_node ]:
                virtual_ports.append( inlet_node )
                continue
            
            if inlet_temp > self._node_temperatures[ inlet_node ]:
                flow_direction = 'up'
                step = -1
            else:
                flow_direction = 'down'
                step = 1
            
            current_node = inlet_node
            while True:
                if flow_direction == 'up' and current_node == 0:
                    virtual_port_node = 0
                    break
                if flow_direction == 'down' and current_node == self._n_nodes - 1:
                    virtual_port_node = self._n_nodes - 1
                    break
                if inlet_temp == self._node_temperatures[ current_node ]:
                    virtual_port_node = current_node
                    break
                
                if (  ( flow_direction ==   'up' and inlet_temp < self._node_temperatures[ current_node + step ] )  or
                      ( flow_direction == 'down' and inlet_temp > self._node_temperatures[ current_node + step ] )      ):
                    
                    diff_1 = abs( inlet_temp - self._node_temperatures[ current_node ] )
                    diff_2 = abs( inlet_temp - self._node_temperatures[ current_node + step ] )
                    
                    if diff_2 < diff_1:
                        virtual_port_node = current_node + step
                    else:
                        virtual_port_node = current_node
                        
                    break
                
                current_node = current_node + step
                
            virtual_ports.append( virtual_port_node )
        
        assert len( virtual_ports ) == len( self._inlet_nodes )
        
        if self._inlet_mode == 'temperature_seeking':
            
            for i, virtual_port_node in enumerate( virtual_ports ):
                distributions_list.append( [ inlet_flowrates[ i ]*( node == virtual_port_node ) for node in range( self._n_nodes ) ] )
                
            return distributions_list
        
        assert self._inlet_mode == 'AFD'
        
        distributions_list = [ [ 0 ]*self._n_nodes for i in range( len( self._inlet_nodes ) ) ]
            
        loss_factor = max( [ min ( [ (1 - self._alpha)/(self._n_nodes - 1) , 1 ] ) , 0 ] )
        
        for inlet_index in range( len( self._inlet_nodes ) ):
            
            virtual_port_node = virtual_ports[ inlet_index ]
            if virtual_port_node == self._inlet_nodes[ inlet_index ]:
                distributions_list[ inlet_index ][ virtual_port_node ] = inlet_flowrates[ inlet_index ]
                continue
            
            if virtual_port_node < self._inlet_nodes[ inlet_index ]:
                step = -1
            else:
                step = 1
            
            dFlow = inlet_flowrates[ inlet_index ]*loss_factor
            
            current_node = self._inlet_nodes[ inlet_index ]
            remaining_flow = inlet_flowrates[ inlet_index ]
            
            while True:
                
                if any( [  current_node == virtual_port_node, remaining_flow <= dFlow, step == -1 and current_node == 0, step == 1 and current_node == self._n_nodes - 1 ] ):
                    distributions_list[ inlet_index ][current_node] = remaining_flow
                    break
                
                distributions_list[ inlet_index ][current_node] = dFlow
                remaining_flow = remaining_flow - dFlow
                current_node = current_node + step
        
        assert len( distributions_list ) == len( self._inlet_nodes )
        assert all( [ len( distribution ) == self._n_nodes for distribution in distributions_list ] )
        return distributions_list
    
    def _mix_nodes(self, temps_list):
        """
        Private method to correct temperature inversions,
        i.e., the condition by which
        a node is hotter than the node above it.
        
        This is done by mixing the nodes involved in
        temperature inversions until
        all temperature inversions are corrected.
        
        Parameters
        ----------
        temps_list : list of float
            List of node temperatures, in
            °C. The first value corresponds
            to the top node; the last
            value corresponds to
            the bottom node.
            
        Returns
        -------
        list of float
            Same format as the input,
            with corrrected temperature values.
        
        """
        
        if self._n_nodes == 1:
            return temps_list
        
        mixed_nodes = [ { 'original_node_numbers': [ i ], 'temp': temps_list[ i ] } for i in range( len( temps_list ) ) ]
        
        while True:
            
            if all(  [ mixed_nodes[ i ][ 'temp' ] >= mixed_nodes[ i + 1 ][ 'temp' ] for i in range( len( mixed_nodes ) - 1 ) ]  ):
                break
            
            for i in range( len( mixed_nodes ) - 1 ):
                
                if mixed_nodes[ i ][ 'temp' ] < mixed_nodes[ i + 1 ][ 'temp' ]:
                    
                    total_mass = len( mixed_nodes[ i ][ 'original_node_numbers' ] ) + len( mixed_nodes[ i + 1 ][ 'original_node_numbers' ] )
                    
                    temp = ( ( len( mixed_nodes[   i   ][ 'original_node_numbers' ] ) / total_mass ) * mixed_nodes[   i   ][ 'temp' ] +
                             ( len( mixed_nodes[ i + 1 ][ 'original_node_numbers' ] ) / total_mass ) * mixed_nodes[ i + 1 ][ 'temp' ]   )
                    
                    nodes_list = mixed_nodes[ i ][ 'original_node_numbers' ] + mixed_nodes[ i + 1 ][ 'original_node_numbers' ]
                    
                    mixed_nodes[ i ] = { 'original_node_numbers': nodes_list , 'temp': temp }
                    
                    mixed_nodes.pop( i + 1 )
                    
                    break
        
        result = [ np.nan ]*self._n_nodes
        for dictionary in mixed_nodes:
            for node_number in dictionary[ 'original_node_numbers' ]:
                result[ node_number ] = dictionary[ 'temp']
        
        return result
    
    def _iteration( self, inlet_flowrates_distribution, inlet_temps,
                    Tamb, time_step, T_avg_list_previous ):
        """
        Private method that
        carries out the main algorithm
        to model the evolution
        of the nodes' temperatures
        during a time step.
        
        The method returns two lists:
            
            - One list contains the average
              temperatures of the tank's
              nodes during the time step.
            - The other list contains the
              temperatures of the tank's
              nodes at the end of the time step.
        
        Parameters
        ----------
        inlet_flowrates_distribution : list of list of float
            Object returned by the
            method StorageTank._set_inlet_flows.
            It defines how the flows
            entering the tank get
            distributed along the tank's nodes.
            See the aforementioned method for
            more information on
            the format of this parameter.
        
        inlet_temps : list of float
            Temperatures of the flows
            entering the tank (°C). Each value
            in the list corresponds to
            one of the inlet ports of the tank.
        
        Tamb : float
            Ambient temperature in °C.
        
        time_step : float
            Time step length in seconds.
        
        T_avg_list_previous : list of float
            T_avg_list returned by this
            method in the previous iteration.
        
        Returns
        -------
        T_avg_list : list of float
            Average temperatures of the
            tank's nodes during
            the time step (°C).
            The first value corresponds
            to the top node; the last
            value corresponds
            to the bottom node.
        
        T_final_list : list of float
            Temperatures of the tank's
            nodes at the end of the time step (°C).
            The first value corresponds to
            the top node; the last value
            corresponds to the bottom node.
        
        """
        # Case 1: The tank has only 1 node
        if self._n_nodes == 1:
            a = -self._nodal_edge_area*self._edge_loss_coeff
            b = self._nodal_edge_area*self._edge_loss_coeff*Tamb
            a = a - self._cross_area*self._top_loss_coeff
            b = b + self._cross_area*self._top_loss_coeff*Tamb
            a = a - self._cross_area*self._bottom_loss_coeff
            b = b + self._cross_area*self._bottom_loss_coeff*Tamb
            a = a - self._fluid_cp * sum( [ inlet_flowrates_distribution[ inlet_node_index ][ 0 ] for inlet_node_index in range( len( self._inlet_nodes ) ) ] )
            b = b + self._fluid_cp * sum( [ inlet_flowrates_distribution[ inlet_node_index ][ 0 ]*inlet_temps[ inlet_node_index ] for inlet_node_index in range( len( self._inlet_nodes ) ) ] )
            a = a/self._node_thermal_capacity
            b = b/self._node_thermal_capacity
            T_final = float( ( self._node_temperatures[ 0 ] + b/a ) * np.exp( a*time_step ) - b/a )
            T_avg = float( ( 1 / ( a*time_step ) ) * ( self._node_temperatures[ 0 ] + b/a ) * ( np.exp( a * time_step ) - 1 ) - b/a )
            return [ T_avg ], [ T_final ]
        
        # Case 2: The tank has more than one node
        T_avg_list = [  ]
        T_final_list = [  ]
        # The values of a_i and b_i of each node are determined (first without dividing by the thermal capacity of the node)
        for node in range( self._n_nodes ):
            a = -self._nodal_edge_area*self._edge_loss_coeff
            b = self._nodal_edge_area*self._edge_loss_coeff*Tamb
            flow_in = sum( [ inlet_flowrates_distribution[ inlet_node_index ][ node ] for inlet_node_index in range( len( self._inlet_nodes ) ) ] )
            a = a - self._fluid_cp * sum( [ inlet_flowrates_distribution[ inlet_node_index ][ node ] for inlet_node_index in range( len( self._inlet_nodes ) ) ] )
            b = b + self._fluid_cp * sum( [ inlet_flowrates_distribution[ inlet_node_index ][ node ]*inlet_temps[ inlet_node_index ] for inlet_node_index in range( len( self._inlet_nodes ) ) ] )
            
            flow_out = 0
            if node in self._outlet_nodes:
                for outlet_node_index, outlet_node in enumerate( self._outlet_nodes ):
                    if node == outlet_node:
                        flow_out = flow_out + sum( inlet_flowrates_distribution[ outlet_node_index ] )
            
            if node == 0:
                flow_below = flow_out - flow_in
                a = a - self._cross_area*self._top_loss_coeff
                a = a - self._fluid_thermal_conductivity*self._cross_area/self._node_height
                b = b + self._cross_area*self._top_loss_coeff*Tamb
                b = b + self._fluid_thermal_conductivity*self._cross_area*T_avg_list_previous[ node + 1 ]/self._node_height
                if flow_below > 0:
                    a = a - flow_below*self._fluid_cp
                    b = b + flow_below*self._fluid_cp*T_avg_list_previous[ node + 1 ]
                flow_above = -flow_below
            
            elif node == self._n_nodes - 1:
                a = a - self._cross_area*self._bottom_loss_coeff
                a = a - self._fluid_thermal_conductivity*self._cross_area/self._node_height
                b = b + self._cross_area*self._bottom_loss_coeff*Tamb
                b = b + self._fluid_thermal_conductivity*self._cross_area*T_avg_list_previous[ node - 1 ]/self._node_height
                if abs(flow_above + flow_in - flow_out) > 1e-8:
                    raise Exception("StorageTank: Flow balance error.")
                if flow_above > 0:
                    a = a - flow_above*self._fluid_cp
                    b = b + flow_above*self._fluid_cp*T_avg_list_previous[ node - 1 ]
            
            else:
                flow_below = flow_out - flow_in - flow_above
                a = a - 2*self._fluid_thermal_conductivity*self._cross_area/self._node_height
                b = b + self._fluid_thermal_conductivity*self._cross_area*T_avg_list_previous[ node + 1 ]/self._node_height
                b = b + self._fluid_thermal_conductivity*self._cross_area*T_avg_list_previous[ node - 1 ]/self._node_height
                if flow_above > 0:
                    a = a - flow_above*self._fluid_cp
                    b = b + flow_above*self._fluid_cp*T_avg_list_previous[ node - 1 ]
                if flow_below > 0:
                    a = a - flow_below*self._fluid_cp
                    b = b + flow_below*self._fluid_cp*T_avg_list_previous[ node + 1]
                flow_above = -flow_below
            # The actual values of a_i and b_i are determined by dividing by the thermal capacity of the nodes
            a = a/self._node_thermal_capacity
            b = b/self._node_thermal_capacity
            # Average temperatures and temperatures at the end of the time step are determined.
            T_final = float( ( self._node_temperatures[ node ] + b/a ) * np.exp( a*time_step ) - b/a )
            T_avg = float( ( 1 / ( a*time_step ) ) * ( self._node_temperatures[ node ] + b/a )*( np.exp( a*time_step ) - 1 ) - b/a )
            T_avg_list.append( T_avg )
            T_final_list.append( T_final )
            
        return T_avg_list, T_final_list
    
    def __setattr__(self, name, value):
        """
        Method to extend the
        attribute setting of the class.
        
        It prevents the user from
        setting attributes whose
        names begin with "inlet"
        and "outlet."
        """
        
        if type(name) is not str:
            raise TypeError("StorageTank.__setattr__: 'name' must be a string.")
            
        if name.startswith("inlet"):
            raise AttributeError("StorageTank: Inlets must be set with the method StorageTank.set_connections.")
                
        if name.startswith("outlet"):
            AttributeError("StorageTank: Outlets cannot be modified after initialization.")
        
        super().__setattr__(name, value)
    
    def set_connections(self, **kwargs):
        """
        Specify the devices to which
        the storage tank's inlet
        ports are connected.
        
        All arguments provided must
        be instances of :ref:`sercpy.devices.Outlet <class_outlet>`.
        
        Inlets can be re-defined as
        many times as needed by
        using this method.
        
        The total number of inlets
        expected to be specified by this method is
        equal to the number of inlets,
        which can be specified at initialization
        or through the attribute `io_relative_heights`.
        
        The method does not expect all
        inlets to be defined at the
        same time. However, all
        inlets must be defined before
        carrying out a simulation
        using the `StorageTank` instance.
        
        Parameters
        ----------
        inlet_1, inlet_2, ... : :ref:`Outlet <class_outlet>`
            Keyword arguments named
            `inlet_<i>`, where `<i>` is an
            integer between 1 and the
            number of inlet ports of the tank.
        
        """
        
        if not hasattr( self, "_inlet_nodes" ):
            raise AttributeError("StorageTank.set_connections: Inlet and outlet nodes have not been defined. The attribute 'io_relative_heights' must be set to fix this.")
        
        n_inlets = len( self._inlet_nodes )
        
        if len( kwargs ) > n_inlets:
            raise TypeError(f"StorageTank.set_connections: The tank has {n_inlets} inlets and {len( kwargs )} connections were specified.")
        
        for name in kwargs:
            if name.startswith( "controller" ):
                raise TypeError("StorageTank.set_connections: StorageTank instances do not expect a controller.")
            name_split = name.split( '_' )
            if not ( len( name_split ) == 2 and name_split[0] == 'inlet' ):
                raise TypeError(f"StorageTank.set_connections: Unexpected argument '{name}'. Arguments must have the format 'inlet_<i>' where <i> represents an integer value from 1 to the number of inlets of the tank.")
            try:
                inlet_number = int( name_split[1] )
            except:
                raise TypeError(f"StorageTank.set_connections: Unexpected argument '{name}'. Arguments must have the format 'inlet_<i>' where <i> represents an integer value from 1 to the number of inlets of the tank.")
            if not ( inlet_number >= 1 and inlet_number <= n_inlets ):
                raise TypeError(f"StorageTank.set_connections: Unexpected argument '{name}'. Arguments must have the format 'inlet_<i>' where <i> represents an integer value from 1 to the number of inlets of the tank.")
        
        super().set_connections( **kwargs )
    
    def compute_outputs(self, operating_conditions, iteration_number, *,
                        inlet_flowrates = None, inlet_states = None,
                        Tamb = None, time_step = None):
        """
        Method to compute the
        outputs of the storage tank.
        
        The following attributes of the `StorageTank` instance
        are updated when this method is called
        (unless convergence is achieved; in
        that case only that attribute is updated):
            
            - convergence
            - outlet_1, outlet_2, outlet_3, etc.
              (state and flowrate of each outlet)
            - dE
            - Q_loss
            - internal_convergence
            - iterations
        
        **The first two parameters are
        meant to be used in the
        context of a simulation.
        All the other parameters are
        keyword-only and are meant for
        users to obtain results
        outside of simulations.**
        
        Parameters
        ----------
        operating_conditions : dict
            Dictionary returned by an
            :doc:`OperatingConditions
            </operating_conditions/operating_conditions>`
            instance when the method
            :doc:`OperatingConditions.get_conditions
            </operating_conditions/operating_conditions_methods/get_conditions>`
            is called. 
        
        iteration_number : int
            Number of the iteration.
        
        inlet_flowrates : list of float
            List of flowrates entering the tank (kg/s) (one per inlet).
        
        inlet_states : list of :doc:`FluidState </fluids/fluidstate_class>`
            List of :doc:`FluidState </fluids/fluidstate_class>` instances defining the state of the fluid entering the tank (one per inlet)
        
        Tamb : float
            Ambient temperature surrounding the tank (°C).
        
        time_step : float
            Time step in seconds.
        
        Returns
        -------
        None
        
        """
        
        if not hasattr(self, "_inlet_nodes"):
            raise AttributeError("StorageTank.compute_outputs: Inlet and outlet nodes have not been defined. The attribute 'io_relative_heights' must be set to fix this.")
        
        if operating_conditions is None and iteration_number is None:
            if any([ variable is None for variable in [ inlet_flowrates, inlet_states, Tamb, time_step ] ]):
                raise TypeError("StorageTank.compute_outputs: Not all parameters needed for manual mode were provided. Parameters needed: inlet_flowrates, inlet_states, Tamb, time_step.")
            self._convergence = False
            
        elif operating_conditions is None or iteration_number is None:
            raise TypeError("StorageTank.compute_outputs: Both 'operating_conditions' and 'operating_conditions' must be provided in simulation mode. None of them must be provided in manual mode.")
        
        else:
            
            if type( operating_conditions ) is not dict:
                raise TypeError("StorageTank.compute_outputs: Parameter 'operating_conditions' must be a dictionary.")
            if not ( type( iteration_number ) is int and iteration_number >= 0 ):
                raise TypeError("StorageTank.compute_outputs: Parameter 'iteration_number' must be an 'int'. Its value must be >= 0.")
            
            inlet_flowrates = []
            inlet_states = []
            for i in range( len( self._inlet_nodes ) ):
                if not hasattr( self, "inlet_" + str( i + 1 ) ):
                    raise AttributeError( f"StorageTank.compute_outputs: { 'inlet_' + str( i + 1 ) } has not been defined. Use the method StorageTank.set_connections." )
                inlet = getattr( self, "inlet_" + str( i + 1 ) )
                try:
                    inlet_flowrates.append( inlet.flowrate )
                    inlet_state = inlet.state
                except AttributeError:
                    self._convergence = False
                    return
                if not inlet_state.fluid is self._stored_fluid:
                    raise ValueError(f"StorageTank.compute_outputs: Fluid entering through inlet {i + 1} is not the same fluid that is stored by the tank.")
                inlet_states.append( inlet_state )
                
            if iteration_number == 0:
                self.compute_input_convergence( prior = False )
            else:
                self.compute_input_convergence()
                if self._convergence:
                    return
            
            Tamb = operating_conditions[ 'Tamb' ]
            time_step = operating_conditions[ 'time_step' ]
        
        inlet_temps = [ state_in.T for state_in in inlet_states ]
        self._inlet_temps_last = inlet_temps
        self._time_step_last = time_step
        
        inlet_flowrates_distribution = self._set_inlet_flows( inlet_flowrates, inlet_temps )
        
        if iteration_number is None or iteration_number == 0 or not hasattr( self, "_T_avg_list_init" ):
            self._T_avg_list_init = self._node_temperatures
            self._T_final_list_init = self._node_temperatures
        
        # The result of "iteration 0" is defined as the current nodes' temperatures
        T_avg_list_previous = self._T_avg_list_init
        T_final_list_previous = self._T_final_list_init
        
        # Outputs are determined by using the Tank.iteration method iteratively
        it = 0
        while True:
            T_avg_list_new, T_final_list_new = self._iteration( inlet_flowrates_distribution, inlet_temps,
                                                                Tamb, time_step, T_avg_list_previous )
            it = it + 1
            
            if ( all( abs( T_avg_1   - T_avg_2   ) < self._internal_tolerance for T_avg_1  , T_avg_2   in zip( T_avg_list_previous  , T_avg_list_new  ) ) and
                 all( abs( T_final_1 - T_final_2 ) < self._internal_tolerance for T_final_1, T_final_2 in zip( T_final_list_previous, T_final_list_new) )     ):
                
                self._internal_convergence = True
                self._iterations = it
                break
            if it == self._max_iterations:
                self._internal_convergence = False
                self._iterations = it
                break
            T_avg_list_previous = T_avg_list_new
            T_final_list_previous = T_final_list_new
        
        self._T_avg_list_init = T_avg_list_new
        self._T_final_list_init = T_final_list_new
            
        # Nodes are mixed if temperature inversions are detected (see StorageTank._mix_nodes method)
        T_final_list_new = self._mix_nodes( T_final_list_new )
        # Outputs are defined
        
        for i in range( len( self._outlet_nodes ) ):
            outlet = getattr( self, "outlet_" + str( i + 1 ) )
            outlet.flowrate = inlet_flowrates[ i ]
            outlet.state = self._stored_fluid.state( T = T_avg_list_new[ self._outlet_nodes[ i ] ] )
        
        self._new_temperatures = T_final_list_new
        
        self._dU = self._node_thermal_capacity * sum( [  self._new_temperatures[ node ] - self._node_temperatures[ node ] for node in range( len( self._new_temperatures ) )  ] )
        
        Heat_Loss_Rate = self._nodal_edge_area * self._edge_loss_coeff * sum([ T_avg_list_new[ node ] - Tamb for node in range( len( T_avg_list_new ) ) ] )
        Heat_Loss_Rate = Heat_Loss_Rate + self._cross_area * self._top_loss_coeff * ( T_avg_list_new[ 0 ] - Tamb )
        Heat_Loss_Rate = Heat_Loss_Rate + self._cross_area * self._bottom_loss_coeff * ( T_avg_list_new[ -1 ] - Tamb )
        
        self._Q_loss = Heat_Loss_Rate
        self._iterations = it
    
    def update_state( self ):
        """
        Update the nodes' temperatures.
        
        This method set the nodes'
        temperatures to the values
        computed at the end of the time step,
        the last time the method
        `Tank.compute_outputs was used`.
        
        This method also updates the
        following attributes
        of the `StorageTank` instance:
            
            - top_temp
            - bottom_temp
            
        Returns
        -------
        None
        
        """
        if not hasattr( self, "_new_temperatures" ):
            raise AttributeError("StorageTank.update_state: New node temperatures have not been computed yet. Most certainly, the method StorageTank.compute_outputs has not been called successfully yet.")
        
        # Correct node temperatures
        
        dU_1 = self._dU
        
        dU_2 = -self._Q_loss * self._time_step_last
        for i in range( len( self._outlet_nodes ) ):
            outlet = getattr( self, "outlet_" + str( i + 1 ) )
            dU_2 = dU_2 + outlet.flowrate * ( self._stored_fluid.state( T = self._inlet_temps_last[ i ] ).h - outlet.state.h ) * self._time_step_last
        
        dU_imbalance = dU_2 - dU_1
        
        # Compute temp to add to each node
        extra_temp = dU_imbalance / ( self._n_nodes * self._node_thermal_capacity )
        
        self._new_temperatures = [ temp + extra_temp for temp in self._new_temperatures ]
        
        self._node_temperatures = self._new_temperatures