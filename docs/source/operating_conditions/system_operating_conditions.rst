System operating conditions
===========================

The first step in the process of implementing a simulation in **SERCpy** is to create a dataset of the conditions to which the system is subject in a typical operation year.

These conditions are split into two major categories:

    - Meteorological conditions are aqcuired and processed by the class :doc:`MeteoProfile <meteo_profile>`.
    - Demand conditions, which encompass all features of the flow that must be heated by the thermal system hour-by-hour during the year, are constructed by the class :doc:`DemandProfile <demand_profile>`.

The information of these two classes is then processed and provided to the simulation with the class :doc:`Operating Conditions <operating_conditions>`.

.. toctree::
  :hidden:

  meteo_profile
  demand_profile
  operating_conditions
  MeteoProfile_tutorial
  DemandProfile_tutorial
  OperatingConditions_tutorial
