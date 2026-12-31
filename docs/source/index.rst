.. meta::
   :description: SERCpy is a Python library for simulating solar thermal energy systems, developed by SERC Chile.
   :google-site-verification: 6R5fAyWNn8i0zVDU4_7Q34jGRzfwpwUUWFtJVOXYSOM

.. figure:: /images/serc_logo.png
   :alt: SERC Chile Logo
   :width: 350px
   :align: left
   :target: https://sercchile.cl/en/

.. raw:: html

   <div style="clear: both; margin-bottom: 0.75em;"></div>

SERCpy: Solar thermal energy simulations in Python
==================================================

**The library and the documentation are still under development**

**SERCpy** is a Python library for advanced simulation of solar thermal energy systems, developed by `Chilean organization Solar Energy Research Center (SERC) <https://sercchile.cl/en/>`_.

New to **SERCpy**? The :doc:`Getting started <getting_started/getting_started>` section walks you through your first steps, from how to install the library to running your first simulation and analyzing its results.

Features
--------

.. figure:: /images/system_1_layout_no_frame.png
   :alt: Built-in system layout
   :width: 600px
   :align: center
   
   Built-in system layout that can be simulated with **SERCpy**.

.. raw:: html

   <div style="clear: both; margin-bottom: 1.5em;"></div>

.. figure:: /images/solar_power_heat_map.png
   :alt: Solar power heat map
   :width: 600px
   :align: center
   
   Heat map of the thermal power produced by the solar field of a simulated system.

.. raw:: html

   <div style="clear: both; margin-bottom: 1.5em;"></div>

.. figure:: /images/power_to_load_heat_map.png
   :alt: Solar power heat map
   :width: 600px
   :align: center
   
   Heat map of the power delivered to the thermal load during a simulation.

.. raw:: html

   <div style="clear: both; margin-bottom: 1.5em;"></div>

.. figure:: /images/monthly_energy_distribution.png
   :alt: Solar power heat map
   :width: 600px
   :align: center
   
   Monthly contributions of solar and conventional thermal energy to the thermal load.

.. raw:: html

   <div style="clear: both; margin-bottom: 1.5em;"></div>

.. figure:: /images/2Dgrid_matrix.png
   :alt: Two-dimensional parameter grid result
   :width: 450px
   :align: center
   
   Yearly solar fraction for different sizings of a solar thermal system.

.. raw:: html

   <div style="clear: both; margin-bottom: 1.5em;"></div>

Contents
--------

.. toctree::
   :maxdepth: 2
   :titlesonly:
   :includehidden:
   
   getting_started/getting_started
   simulation/SimulationIn3Steps_tutorial
   simulation/grid/Grid_tutorial
   operating_conditions/system_operating_conditions
   devices/devices
   simulation/system_simulations
   fluids/fluids
   units/units
