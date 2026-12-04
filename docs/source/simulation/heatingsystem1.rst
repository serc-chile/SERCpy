HeatingSystem1
==============

`HeatingSystem1` is a class derived from `Simulation` that represents a typical solar heating system layout. As Figure 1 shows, it is a system in which a solar installation operates in series with a conventional boiler, thus pre-heating the thermal load flow. The solar installation consists of a solar field that delivers energy to a storage tank, from which the thermal energy is finally delivered to the load.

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

Storage Tank (TES)
^^^^^^^^^^^^^^^^^^

The thermal energy storage tank is modeled with a :doc:`StorageTank </devices/storage/storagetank_class>` instance. This object can be provided by the user with the initialization parameter `storage_tank`. If this parameter is skipped, the tank is sized internally based on the solar field.

Auxiliary boiler
^^^^^^^^^^^^^^^^

It is assumed that the auxiliary heater of the system is the same conventional heater currently used as thermal energy source. This heater is modeled with the class `AutomaticBoiler`, which represents a heater that automatically provides the remaining energy needed for the load flow to reach its setpoint temperature. Although this object must be **always** introduced by the user, it must not necessarily be specified as an initialization argument of `HeatingSystem1` (which is done with the parameter `conventional_heater`). Another way of providing this object is as an attribute of the :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance mentioned above. In order for this to work, a heater must have been specified when initializing the :doc:`DemandProfile </demand_profile/demand_profile_class>` instance (parameter `heater`) that was used thereafter to define the :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance.

Heat Exchangers (HX1, HX2)
^^^^^^^^^^^^^^^^^^^^^^^^^^

Both heat exchangers of the system are modeled as instances of the class :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`. If not provided, they are defined internally assuming an effectiveness of `0.85` under nominal operating conditions. HX1 represents the heat exchanger through which the storage tank receives thermal energy from the solar field, whereas HX2 represents the heat exchanger from which the thermal load flow gets heated with energy from the storage tank.

Controller 1 (C1)
^^^^^^^^^^^^^^^^^

Controller C1 is the simplest of the three controllers present in the system. All it does is turning on the pump that propels the heat transfer fluid through the solar field when the irradiance on the plane of the collectors surpasses a certain minumum value. This minimum value is set by the user with the initialization parameter `min_irraidance`.

Controller 2 (C2)
^^^^^^^^^^^^^^^^^

Controller C2

Both heat exchangers of the class 

.. currentmodule:: sercpy.simulation

.. autoclass:: HeatingSystem1
