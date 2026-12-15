Devices
=======

.. role:: bold-code(code)
.. currentmodule:: sercpy.devices

The concept of "device", in the context of **SERCpy**, encompasses the classes that model the components of a solar thermal energy system, such as:

- :doc:`Solar fields <solar/solar_field_class>`
- :doc:`Storage tanks <storage/storagetank_class>`
- :doc:`Heat Exchangers <heat_exchanger/heat_exchanger_class>`
- :doc:`Controllers <controller/controller>`
- :doc:`Pumps <pump/pump>`
- :doc:`Boilers <boiler/automatic_boiler_class>`
- :doc:`Flow diverters <junctions/flow_diverter>`
- :doc:`Flow mixers <junctions/flow_mixer>`

In addition to the devices listed above, another important component of **SERCpy's** simulations is the class :doc:`SystemInlet <system_inlet/system_inlet>`, which does not model an actual device of the system, but is necessary to provide the conditions of the thermal demand to the rest of the system's devices.

The base class for all devices is the class :doc:`Device </devices/device_class>`. Only objects derived from this class can be used as part of a :doc:`Simulation </simulation/simulation_class>`.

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
  junctions/flow_diverter
  junctions/flow_mixer

The two most essential features that any :doc:`Device </devices/device_class>` instance must have are:

    **1. Method** :bold-code:`compute_outputs`
        This is the method that defines what the device does. In the :doc:`base Device class </devices/device_class>`, this method does not do anything, because it is meant to be overriden in any derived class. See :doc:`Device.compute_outputs </devices/device_methods/compute_outputs>` for more details on the standard structure of this method.

    **2. Attribute** :bold-code:`convergence`
        This boolean attribute, which should be updated by the method `compute_outputs`, defines whether the `Device` instance has reached the right conditions for the iterations of the simulation to be terminated. See more details in the :doc:`documentation of the class Device </devices/device_class>`.

Another feature that most devices (excepting :doc:`controllers </devices/controller/controller>`) should have is at least one instance of the class :ref:`Outlet <class_outlet>`, which is documented below. This class is a model for the outlets through which a heat transfer fluid leaves a device.

.. _class_outlet:

Outlet
------

.. autoclass:: Outlet
