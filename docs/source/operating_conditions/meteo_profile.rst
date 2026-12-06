Meteorological Profiles
=======================

The first and most fundamental step for achieving an accurate simulation of a solar energy system is to have precise data of the solar resource in the place where the simulation is carried out. **SERCpy** works with a kind of meteorological data known as "typical meteorological year" (TMY). Such a dataset is constructed by taking several years of meteorological data, and then constructing a single year by concatenating months of different years that are closest to the "expected conditions" for that month. Data of this type commonly has hourly resolution (i.e. 8760 data samples in total), but **SERCpy** can also process data files with up to 1-minute resolution, always considering that the data encompasses an entire year.  

Another factor that can greatly influence the performance of a solar energy system, and contribute to determine the scale of the storage device needed, is how power demand by the thermal load and availability of solar irradiance are sinchronized in time. In addition to the features of the class :doc:`DemandProfile </operating_conditions/demand_profile>`, which allow the user to establish highly detailed demand profiles, the class :doc:`MeteoProfile </operating_conditions/meteo_profile>` can automatically detect the time zone to which a certain location belongs; this includes the eventual use of daylight saving time. Why is this important? Not considering this factor would cause that, in practice, energy demand gets displaced in time by one hour during approximately half of the year. 

Follow the :doc:`tutorial on the class <MeteoProfile_tutorial>` to get familiarized with the different construction modes of the class and some of the most relevant construction parameters, and then see the :doc:`documentation of the class and its methods </operating_conditions/meteo_profile>` to delve deeper into the available functionalities and the parameters they work with.

Class MeteoProfile
------------------

.. currentmodule:: sercpy.meteo_profile

.. autoclass:: MeteoProfile

.. toctree::
  :hidden:

  meteo_profile_methods/get_conditions
  meteo_profile_methods/compute_poa_irradiance
  meteo_profile_methods/download_tmy
  meteo_profile_methods/get_timezone
  meteo_profile_methods/is_Chile
  meteo_profile_methods/altitude_to_pressure

Methods
^^^^^^^

:doc:`MeteoProfile.get_conditions <meteo_profile_methods/get_conditions>`
    	Get the meteorological conditions for a certain instant or time period.

:doc:`MeteoProfile.compute_poa_irradiance <meteo_profile_methods/compute_poa_irradiance>`
    Compute the conditions relative to a specific solar field.

:doc:`MeteoProfile.download_tmy <meteo_profile_methods/download_tmy>`
    Download a TMY profile within the Chilean territory.

:doc:`MeteoProfile.get_timezone <meteo_profile_methods/get_timezone>`
    Determine the time zone to which a location corresponds.

:doc:`MeteoProfile.is_Chile <meteo_profile_methods/is_Chile>`
    	Determine whether a certain location lies within the Chilean territory.

:doc:`MeteoProfile.altitude_to_pressure <meteo_profile_methods/altitude_to_pressure>`
    Compute the atmoshperic pressure from the altitude.
