Device.set_connections
======================

The method `set_connections` of the class :doc:`Device </devices/device_class>` is essential for users that need to implement their own system layouts. It allows the user to establish how the thermal system's components are connected to each other.

See the following image and the code below to learn how the connections shown in the image should be established.

.. figure:: /images/connections_example.png
   :alt: Example system layout
   :width: 420px
   :align: center

.. raw:: html

   <div style="margin-bottom: 1.5em;"></div>

The following code shows how the system layout shown in the image above should be constructed. The code is **not** completely functional as-is; the parameters to initialize the devices (`solar_field`, `HX1`, `TES`, `pump_1`, and `pump_2`) must be defined first.

.. code-block:: python
    
    from sercpy.solar import SolarField
    from sercpy.storage import StorageTank
    from sercpy.heat_exchanger import HeatExchanger
    from sercpy.pump import Pump

    solar_field = SolarField(
        
        # Parameters of the class SolarField
        
        )

    HX1 = HeatExchanger(
        
        # Parameters of the class HeatExchanger
        
        )

    TES = StorageTank(

        # Parameters of the class StorageTank

        )

    pump_1 = Pump(

        # Parameters of the class Pump

        )

    pump_2 = Pump(

        # Parameters of the class Pump

        )

    # Connect the solar field to pump_1
    solar_field.set_connections( inlet = pump_1.outlet )

    # Connect pump_1 to the heat exchanger
    pump_1.set_connections( inlet = HX1.outlet_source )

    # Connect both inlets of the heat exchanger
    HX1.set_connections( inlet_source = solar_field.outlet, inlet_load = pump_2.outlet )

    # Connect pump_2 to the tank
    pump_2.set_connections( inlet = TES.outlet_1 )

    # Connect the tank to the outlet of the heat exchanger
    TES.set_connections( inlet_1 = HX1.outlet_load )

.. currentmodule:: sercpy.devices

.. automethod:: Device.set_connections
