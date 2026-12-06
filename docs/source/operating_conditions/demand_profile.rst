Demand Profiles
===============

Solar energy is intermittent by nature. For this reason, being able to estimate the power demanded by a thermal load with a high time-resolution is a crucial step in the development of an accurate simulation of a solar thermal energy system that would, eventually, deliver energy to that thermal load.

Another factor that can greatly impact the performance of a solar thermal system is the fact that thermal loads tend to demand more energy during time periods in which solar energy availability is lower, such as winter, and on days with lower temperature in general.

`DemandProfile` is a class provided by **SERCpy** that seeks to address both of these issues. It has several construction modes so that the users can choose the one that best matches their case and the data they have access to.

Follow the :doc:`tutorial on the class <DemandProfile_tutorial>` to get familiarized with the its construction modes and some of the most relevant construction parameters, and then see the documentation of the class and its methods (below) to delve deeper into the available functionalities and the parameters they work with.

Class DemandProfile
-------------------

.. currentmodule:: sercpy.demand_profile

.. autoclass:: DemandProfile

.. toctree::
  :hidden:
  
  demand_profile_methods/get_demand_conditions
  demand_profile_methods/open_profile_app
  demand_profile_methods/from_loadcast
  demand_profile_methods/define_temp_to_factor_func
  demand_profile_methods/compute_Tamb_dependence

Methods
^^^^^^^

:doc:`DemandProfile.get_demand_conditions <demand_profile_methods/get_demand_conditions>`
    Retrieve the demand conditions for a certain instant or time period.

:doc:`DemandProfile.open_profile_app <demand_profile_methods/open_profile_app>`
    Method to open the Profile App of the class, developed on Python's GUI tool Tkinter.

:doc:`DemandProfile.from_loadcast <demand_profile_methods/from_loadcast>`
    Download a TMY profile within the Chilean territory.

:doc:`DemandProfile.define_temp_to_factor_func <demand_profile_methods/define_temp_to_factor_func>`
    Define a Temperature-to-Demand-Factor function.

:doc:`DemandProfile.compute_Tamb_dependence <demand_profile_methods/compute_Tamb_dependence>`
    	Determine the level of dependence of the heat demand on the ambient temperature.

.. _Tamb_dependence:

Dependence on ambient temperature
---------------------------------

Depending on the type of thermal load involved, the heat demand can be more or less dependent on the environmental conditions.
An obvious example is the case of space heating, where the demand can be negligible in summer in comparison to winter.

One of the main features of **SERCpy's** DemandProfile class is that it is capable of modeling how thermal demand varies because of changes in ambient temperature. The method for this is based on the `paper presented by Jesper et al. (DOI: 10.1016/j.ecmx.2021.100085) <https://www.sciencedirect.com/science/article/pii/S2590174521000106>`_.

The authors of the aforementioned work proposed to classify thermal loads in four discrete levels of dependence of the thermal demand on the ambient temperature. The result of applying their method can be visualized in the image below, which shows how the same yearly thermal energy demand gets distributed on a monthly basis by assuming each of the four levels of dependence, which are identified by the integers 0 to 3. The temperature profile used to generate the demand profiles was obtained from `Chilean Ministry of Energy's "Solar Energy Explorer" <https://solar.minenergia.cl/inicio>`_, using the `San Joaquin Campus <https://www.uc.cl/en/about-uc/our-campuses/san-joaquin>`_ of the `Pontifical Catholic University of Chile <https://www.uc.cl/en>`_ as location.

.. figure:: /images/Tamb_dependence_img.png
   :alt: Yearly thermal demand profiles assuming different levels of ambient temperature dependence
   :width: 600px
   :align: center
   
   Results of the same yearly thermal energy demand being distributed throughout the year while assuming different levels of dependence of thermal demand on ambient temperature.

The thermal demand is determined on a daily basis using the average temperature of the corresponding day to obtain a scalar factor that is proportional to the total demand of that day. The dependence level determines how much that scalar factor changes depending on the daily temperature. It was also stated by the authors of the `study <https://www.sciencedirect.com/science/article/pii/S2590174521000106>`_ that the accuracy of the algorithm can be improved by using a corrected version of the daily temperature that also considers the temperature of the three preceding days:

.. math::

   T_{i, \, \mathrm{corr}} = \frac{ T_i + 0.5 \, T_{i-1} + 0.25 \, T_{i-2} + 0.125 \, T_{i-3}  }{1+0.5+0.25+0.125}

This temperature correction method is applied by default by `DemandProfile` instances when they are defined. It can be manually deactivated by setting the parameter `smooth_Tamb_profile` to `False` (see the documentation of `DemandProfile` above).

Two limitations of the method just discussed are the following:

   - **The levels of dependence are discrete.**  
   
    As can be seen in the graphs above, the first dependence level (0) corresponds to a thermal load that presents almost no dependence on ambient temperature, whereas in the second level (1), the thermal demand in June and July is more than twice the demand in December and January. Therefore, there is a considerable spectrum of intermediate cases being left aside.

   - **Most users do now know which dependence level they belong to.**  
   
    The numbers associated with each dependence level (integers 0 to 3) have little mathematical meaning, other than "the larger the value, the steeper the increase in demand when temperature drops". Thus, this classification method has little applicability without a method to determine the level of dependence of each user.

To address the limitations just discussed, **SERCpy** expanded the discrete dependence levels to a continuum from 0 to 3; this means that intermediate dependence levels are now available. Moreover, an algorithm to determine the dependence level was introduced. In order for this algorithm to work, the user has to provide a yearly ambient temperature profile when initializing the `DemandProfile` instance. This can be done either with the argument `Tamb_profile` or with the argument `meteo_profile`  (see the documentation of `DemandProfile` above).

.. currentmodule:: sercpy.demand_profile

Although the algorithm for modeling the dependence on ambient temperature gets triggered automatically when initializing the `DemandProfile` instance, there are some class methods that could be useful for users that want to use this algorithm for other purposes:

   - :meth:`DemandProfile.define_temp_to_factor_func` returns the function that takes daily demand temperature values and returns a scalar factor proportional to the daily thermal demand.
   - :meth:`DemandProfile.compute_Tamb_dependence` determines the level of ambient temperature dependece of the user based on monthly energy demand a temperature data.

