# -*- coding: utf-8 -*-
"""
Created on Tue Dec 15 11:39:41 2026

@author: Adrian Riebel Brummer
"""

from .base import Device, Outlet

class FlowMixer( Device ):
    """
    Model for a two-inlet flow mixer.
    
    Attributes
    ----------
    outlet : :ref:`Outlet <class_outlet>`
        Instance of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing the main fluid outlet of the flow mixer.
    
    Attributes updated by compute_outputs
    -------------------------------------
    convergence : bool
        Boolean value stating whether convergence was achieved
        when computing the flow mixer's outputs. See the attribute `convergence`
        in the :doc:`documentation of the Device base class
        </devices/device_class>`.
    
    Methods
    -------
    compute_outputs
        Method to compute the outputs of the `FlowMixer` instance.
        Besides the flow conditions in the mixer's :ref:`outlet <class_outlet>`,
        the attributes listed in the section **"Attributes updated by
        compute_outputs"** are controlled by this method.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_connections
        Establish the devices to which the flow mixer is connected.
        Keyword arguments expected: `inlet_1` and `inlet_2`.
        See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria of the
        `FlowMixer` instance in the context of a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    """
    def set_connections( self, *, inlet_1 = None, inlet_2 = None ):
        """
        Establish the devices to which the flow mixer is connected.
        Keyword arguments expected: `inlet_1` and `inlet_2`.
        See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`
        for more details.

        Returns
        -------
        None.

        """
        
        super().set_connections( inlet_1 = inlet_1, inlet_2 = inlet_2 )
    
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if not ( type( iteration_number ) is int and iteration_number >= 0 ):
            raise TypeError("FlowMixer.compute_outputs: Argument 'iteration_number' must be an 'int'. Its value must be >= 0.")
        
        if not hasattr( self, "inlet_1" ):
            raise AttributeError( "FlowMixer.compute_outputs: Attribute 'inlet_1' has not been defined. Use the method FlowMixer.set_connections." )
        
        if not hasattr( self, "inlet_2" ):
            raise AttributeError( "FlowMixer.compute_outputs: Attribute 'inlet_2' has not been defined. Use the method FlowMixer.set_connections." )
            
        try:
            flowrate_1 = self.inlet_1.flowrate
            state_in_1 = self.inlet_1.state
            flowrate_2 = self.inlet_2.flowrate
            state_in_2 = self.inlet_2.state
        except AttributeError:
            self._convergence = False
            return
        
        if state_in_1.fluid is not state_in_2.fluid:
            raise ValueError("FlowMixer.compute_outputs: The fluids coming through the two outlets of the mixer must be the same instance of sercpy.fluids.Fluid.")
        
        if iteration_number == 0:
            self.compute_input_convergence( prior = False )
        else:
            self.compute_input_convergence()
            if self._convergence:
                return
        
        fluid = state_in_1.fluid
        
        outlet_flowrate = flowrate_1 + flowrate_2
        self.outlet.flowrate = outlet_flowrate
        
        if outlet_flowrate == 0:
            
            if type( operating_conditions ) is not dict:
                raise TypeError("FlowMixer.compute_outputs: Argument 'operating_conditions' must be a dictionary.")
            
            if not 'Tamb' in operating_conditions:
                raise KeyError("FlowMixer.compute_outputs: Argument 'operating_conditions' must contain a key called 'Tamb'.")
            
            self.outlet.state = fluid.state( T = operating_conditions[ 'Tamb' ] )
            return
        
        outlet_h = ( flowrate_1 * state_in_1.h + flowrate_2 * state_in_2.h ) / outlet_flowrate
        self.outlet.state = fluid.state( h = outlet_h )
        
class FlowDiverter( Device ):
    """
    Model for a two-outlet flow diverter.
    
    This device has two initialization modes:
        
        1. If the parameter `outlet_1_fraction` is specified at
           initialization, the diverter will split the received
           flow so that each of the two outlets **always** receives
           the same fraction of the inlet flow.
        
        2. If no parameter is provided at initialization, it is expected that
           a controller is specified for the diverter through the method
           `FlowDiverter.set_connections` in that case, the control signal of
           the controller is interpreted as the fraction of the total flow 
           that leaves the diverter through `outlet_1`.
           
    Parameters
    ----------
    outlet_1_fraction : float, optional
        Fraction of the total incoming flow that will leave the device through
        `outlet_1` (see the **Attributes** section). Valid range:
        `0 < outlet_1_fraction < 1`. If not provided, the
        splitting of the flows should be controlled by a :doc:`Controller
        </devices/controller/controller>`.
    
    Attributes
    ----------
    outlet_1, outlet_2 : :ref:`Outlet <class_outlet>`
        Instances of the class :ref:`sercpy.devices.Outlet <class_outlet>`
        representing the two fluid outlets of the flow diverter.
    
    Attributes updated by compute_outputs
    -------------------------------------
    convergence : bool
        Boolean value stating whether convergence was achieved
        when computing the flow diverter's outputs. See the attribute `convergence`
        in the :doc:`documentation of the Device base class
        </devices/device_class>`.
    
    Methods
    -------
    compute_outputs
        Method to compute the outputs
        of the `FlowDiverter` instance.
        Besides the flow conditions in
        the diverter's :ref:`outlets <class_outlet>`,
        the attributes listed in the section
        **"Attributes updated by compute_outputs"**
        are controlled by this method.
        See :doc:`Device.compute_outputs
        </devices/device_methods/compute_outputs>`
        for more details.
    
    set_connections
        Establish the devices to which the flow diverter is connected.
        Keyword arguments expected: `inlet` and `controller`.
        The argument `controller` is **only** expected if no
        parameter was specified at initialization
        (see the main documentation of the class).
        See :doc:`Device.set_connections
        </devices/device_methods/set_connections>`
        for more details.
    
    set_convergence_criteria
        Establish the convergence criteria of the
        `FlowDiverter` instance in the context of a simulation.
        See :doc:`Device.set_convergence_criteria
        </devices/device_methods/set_convergence_criteria>`
        for more details.
    
    """
    
    def __init__( self, outlet_1_fraction = None ):
        
        if outlet_1_fraction is not None:
            try:
                outlet_1_fraction = float( outlet_1_fraction )
            except:
                raise TypeError("FlowDiverter: Argument 'outlet_1_fraction' must be convertible to type 'float'.")
            
            if not ( outlet_1_fraction > 0 and outlet_1_fraction < 1 ):
                raise ValueError("FlowDiverter: Argument 'outlet_1_fraction' must be in the range: 0 < outlet_1_fraction < 1.")
            
            self._outlet_1_fraction = outlet_1_fraction
        
        else:
            self._outlet_1_fraction = None
        
        self.outlet_1 = Outlet()
        self.outlet_2 = Outlet()
    
    def set_connections(self, *, inlet = None, controller = None ):
        
        if controller is not None and self._outlet_1_fraction is not None:
            raise TypeError("FlowDiverter.set_connections: A controller cannot be specified if the parameter `outlet_1_fraction` was provided at initialization.")
        
        super().set_connections( inlet = inlet, controller = controller )
        
    def compute_outputs( self, operating_conditions, iteration_number ):
        
        if not ( type( iteration_number ) is int and iteration_number >= 0 ):
            raise TypeError("FlowDiverter.compute_outputs: Argument 'iteration_number' must be an 'int'. Its value must be >= 0.")
        
        if not hasattr( self, "inlet" ):
            raise AttributeError( "FlowDiverter.compute_outputs: Attribute 'inlet' has not been defined. Use the method FlowDiverter.set_connections." )
        
        if self._outlet_1_fraction is None:
            if not hasattr( self, "controller" ):
                raise AttributeError( "FlowDiverter.compute_outputs: Attribute 'controller' has not been defined. Use the method FlowDiverter.set_connections." )
            
            try:
                outlet_1_fraction = self.controller.control_signal
            except AttributeError:
                self._convergence = False
                return
        
        else:
            outlet_1_fraction = self._outlet_1_fraction
        
        try:
            inlet_flowrate = self.inlet.flowrate
            inlet_state = self.inlet.state
        except AttributeError:
            self._convergence = False
            return
        
        self.outlet_1.flowrate = inlet_flowrate * outlet_1_fraction
        self.outlet_2.flowrate = inlet_flowrate * ( 1 - outlet_1_fraction )
        
        if inlet_flowrate == 0:
            if type( operating_conditions ) is not dict:
                raise TypeError("FlowMixer.compute_outputs: Argument 'operating_conditions' must be a dictionary.")
            
            if not 'Tamb' in operating_conditions:
                raise KeyError("FlowMixer.compute_outputs: Argument 'operating_conditions' must contain a key called 'Tamb'.")
            
            outlet_state = inlet_state.fluid.state( T = operating_conditions[ 'Tamb' ] )
            
            self.outlet_1.state = outlet_state
            self.outlet_2.state = outlet_state
            return
        
        self.outlet_1.state = inlet_state
        self.outlet_2.state = inlet_state
        