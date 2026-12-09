Devices
=======

.. currentmodule:: sercpy.devices

The concept of "device", in the context of **SERCpy**, encompasses the classes that model the components of a solar thermal energy system, such as:

- :doc:`Solar fields <solar/solar_field_class>`
- :doc:`Storage tanks <storage/storagetank_class>`
- :doc:`Heat Exchangers <heat_exchanger/heat_exchanger_class>`
- :doc:`Controllers <controller/controller>`
- :doc:`Pumps <pump/pump>`
- :doc:`Boilers <boiler/automatic_boiler_class>`

The base class for all devices is the class :doc:`Device </devices/device_class>`. Only objects derived from this class can be used as part of a :doc:`Simulation </simulation/simulation_class>`.

In addition to the :doc:`Device </devices/device_class>`-derived classes listed above, another important component of **SERCpy's** simulations is the class :doc:`SystemInlet <system_inlet/system_inlet>`, which does not model an actual device of the system, but is necessary to provide the conditions of the thermal demand to the rest of the system's devices.

.. toctree::
  :hidden:
  
  device_class
  solar/solar_field_class
  storage/storagetank_class
  heat_exchanger/heat_exchanger_class
  controller/controller
  pump/pump
  boiler/automatic_boiler_class
  system_inlet/system_inlet

The two most fundamental features that any :doc:`Device </devices/device_class>` instance must have are:

1. Method `compute_outputs`
------------------------

This is the method that defines what the device does. In the :doc:`base Device class </devices/device_class>` it does nothing, since it is meant to de overriden in any derived class. See :doc:`Device.compute_outputs </devices/device_methods/compute_outputs>`.

2. Attribute `convergence`
-----------------------

This attribute...

.. _class_outlet:

Outlet
------

.. autoclass:: Outlet
