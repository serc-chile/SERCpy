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

The base class for all devices is the class :doc:`Device </devices/device_class>`. Only objects derived from this class can be used as part of a :doc:`Simulation </simulation/simulation>`.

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

The fundamental features of a device-type object are:

Method `compute_outputs`
------------------------

This is the method that defines what the device does. Although it is defined in the :doc:`base Device class </devices/device_class>` so that 

Attribute `convergence`
-----------------------

This attribute...

.. _class_outlet:

Outlet
------

.. autoclass:: Outlet
