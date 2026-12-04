HeatingSystem1
==============

`HeatingSystem1` is a class derived from `Simulation` that represents a typical solar heating system layout. As Figure 1 shows, it is a system in which a solar installation operates in series with a conventional boiler, thus pre-heating the thermal load flow. The solar installation consists of a solar heating system that delivers energy to a storage tank, from which the thermal energy is finally delivered to the load.

.. figure:: /images/system_1_layout.png
   :alt: Layout of the system represented by the class HeatingSystem1
   :width: 600px
   :align: center
   
   Figure 1: Layout of the system represented by the class `HeatingSystem1`

Components of the system
------------------------

Operating conditions
^^^^^^^^^^^^^^^^^^^^

Although it is not represented in the image above (Figure 1), a dataset representing the conditions under which the system operates during a typical year is one of the essential inputs needed to initialize an instance of `HeatingSystem1`, as it is for regular `Simulation` instances. This information is provided through an :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance, which is introduced with the initialization parameter `operating_conditions`.

Solar Field
^^^^^^^^^^^

The solar field of the system is modeled with an instance of the class :doc:`SolarField </devices/solar/solar_field_class>`. This object is provided at initialization with the parameter `solar_field`. Along with the :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance just mentioned, they are the only two parameters of the class `HeatingSystem1` that are always needed for a successful initialization.

Storage Tank
^^^^^^^^^^^^

The storage tank

.. currentmodule:: sercpy.simulation

.. autoclass:: HeatingSystem1
