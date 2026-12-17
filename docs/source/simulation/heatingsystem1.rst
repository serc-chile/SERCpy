HeatingSystem1 (built-in system layout)
=======================================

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

It is assumed that the auxiliary heater of the system is the same conventional heater currently used as thermal energy source. This heater is modeled with the class `AutomaticBoiler`, which represents a heater that automatically provides the remaining energy needed for the load flow to reach its setpoint temperature. Although this object must be **always** introduced by the user, it must not necessarily be specified as an initialization argument of `HeatingSystem1` (which is done with the parameter `conventional_heater`). Another way of providing this object is as an attribute of the :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance mentioned above. In order for this to work, a heater must have been specified when initializing the :doc:`DemandProfile </operating_conditions/demand_profile>` instance (parameter `heater`) that was used thereafter to define the :doc:`OperatingConditions </operating_conditions/operating_conditions>` instance.

Heat Exchangers (HX1, HX2)
^^^^^^^^^^^^^^^^^^^^^^^^^^

Both heat exchangers of the system are modeled with instances of the class :doc:`HeatExchanger </devices/heat_exchanger/heat_exchanger_class>`. If not provided, they are defined internally assuming an effectiveness of `0.85` under nominal operating conditions. HX1 represents the heat exchanger through which the storage tank receives thermal energy from the solar field, whereas HX2 represents the heat exchanger from which the thermal load flow gets heated with energy from the storage tank.

Controller 1 (C1)
^^^^^^^^^^^^^^^^^

Controller C1 is the simplest of the three controllers present in the system. All it does is turning on the pump that propels the heat transfer fluid through the solar field when the irradiance on the plane of the collectors surpasses a certain minumum value. This minimum value is set by the user with the initialization parameter `min_irraidance`. The control signal produced by this controller has two possible values only: `1.0` and `0.0`. This implies that the controlled pump either operates with its rated flowrate or it does not operate at all.

Controller 2 (C2)
^^^^^^^^^^^^^^^^^

Controller C2 is an optional controller for the pump that charges the storage tank (see Figure 2). In order for it to be implemented, the initialization parameter `tank_charge_controller` (bool) of `HeatingSystem1` must be set to `True`. The controller works as follows: when the solar field is not producing enough power for the heated flow's temperature to rise more than a certain minimum value, the controller reduces the flowrate produced by the pump, thus increasing the temperature shift undergone by the flow. When this is done, the flowrate is adjusted so that the temperature shift is approximately equal to the minimum value set by the user. This prevents stratification inside the tank from vanishing because the upper part of the tank is receiving large amounts of low-temperature fluid. The minimum temperature change expected can be set by the user with the parameter `tank_charge_min_dT`. If this parameter is not provided, it defaults to `5` (°C) . The main drawback of using this controller is that it considerably increases the simulation time. Therefore, the parameter `tank_charge_controller` is set to `False` by default. This implies that the pump is controlled by the controller C1 (i.e., it operates with its rated flowrate when the solar field is also operating).

.. figure:: /images/controller_2.png
   :alt: Controller 2 operation
   :width: 420px
   :align: center
   
   Figure 2: Controller 2 operation

Controller 3 (C3)
^^^^^^^^^^^^^^^^^

Controller C3 controls the flowrate produced by the pump that extracts water from the storage tank to heat the thermal load (see Figure 3). The logic of the controller is as follows: only when the internal temperature of the storage tank is high enough for the load flow to reach a temperature higher than its setpoint, the controller reduces the flowrate produced by the pump, in order to keep the temperature of the load flow around its setpoint as it leaves the heat exchanger HX2. This has two benefits:

    - It prevents the load flow from reaching temperatures higher than desired, which, depending on the process involved, could be considerably detrimental.
    - It prevents thermal energy from being used unnecessarily, thus keeping it stored inside the tank.

.. figure:: /images/controller_3.png
   :alt: Controller 3 operation
   :width: 420px
   :align: center
   
   Figure 3: Controller 3 operation

.. currentmodule:: sercpy.simulation

.. autoclass:: HeatingSystem1
