Getting started
===============

.. _installation:

Installation
------------

To use SERCpy, first install it using pip:

.. code-block:: console

   (.venv) $ pip install sercpy

.. _apy_key_storing:

Storing the API key for "Energias Renovables" by Chile's Ministry of Energy
---------------------------------------------------------------------------

If you are going to simulate solar energy systems within the Chilean territory and have an API key for `Ministry of Energy's "Energias Renovables" website <https://api.minenergia.cl>`_, use the following code lines to store the key. This will automate the acquisition of meteorological data on all your future simulations.

.. doctest::

   >>> from sercpy.config import set_api_key
   >>> set_api_key( "your_API_Key_as_a_string" )

You can then check whether the API key was saved successfully:

.. doctest::

   >>> from sercpy.config import get_api_key
   >>> print( get_api_key() )
   your_API_Key_as_a_string

After storing the key, meteorological data files will be downloaded automatically when initializing simulations within the Chilean territory.

Running a simulation in 3 steps
-------------------------------

It is strongly recommended to follow :doc:`this tutorial </simulation_tutorial/SimulationIn3Steps_tutorial>` on how to implement and run a simulation. If you already installed **SERCpy**, you can `download the tutorial notebook <https://github.com/serc-chile/SERCpy/releases/download/simulation_tutorial/SimulationIn3Steps_tutorial.zip>`_ to run and modify it locally in your machine.
