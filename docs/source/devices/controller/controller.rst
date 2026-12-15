Controller
==========

.. currentmodule:: sercpy.controller

This section discusses the base `Controller` class. See also the following derived `Controller` classes for specific purposes:

.. rst-class:: compact-list

  - :doc:`SolarController <solarcontroller>`
      Controller that manages the operation of a solar field based on the irradiance level.
  - :doc:`ExcessTempShutDown <excesstempshutdown>`
      Controller that shuts down an energy source (e.g. a solar field) to avoid overheating of an energy storage tank.
  - :doc:`LoadTempController <loadtempcontroller>`
      Controller that manages the heating of a thermal load, assuming that the energy to heat the load comes from a storage tank.
  - :doc:`TankChargeController <tankchargecontroller>`
      Controller that manages the charging process of a thermal energy storage tank.


.. toctree::
  :hidden:

  solarcontroller
  excesstempshutdown
  loadtempcontroller
  tankchargecontroller

.. autoclass:: Controller
