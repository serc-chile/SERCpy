# -*- coding: utf-8 -*-
"""
Created on Thu Oct  8 15:24:12 2026

@author: Adrian Riebel Brummer
"""

from ..meteo_profile.meteo_profile_class import MeteoProfile
from ..demand_profile.demand_profile_class import DemandProfile
import pandas as pd
import numpy as np

class NoTimeStepError(Exception):
    pass

class NonValidMinute(Exception):
    pass

class OperatingConditions:
    """
    Class that provides the operating conditions
    of a solar thermal system
    throughout an entire operation year.
    
    It takes a :doc:`MeteoProfile </operating_conditions/meteo_profile>`
    instance, a :doc:`DemandProfile </operating_conditions/demand_profile>`
    instance, and a time step length to generate
    the data that will be provided to the system simulation.
    
    Parameters
    ----------
    meteo_profile : :doc:`MeteoProfile </operating_conditions/meteo_profile>`
        Object from which the meteorological data
        (ambient temperature, irradiance, mains water temperature, etc)
        is extracted.
    
    demand_profile : :doc:`DemandProfile </operating_conditions/demand_profile>`
        Object from which the demand data
        (i.e. demanded flowrate, temperature setpoint and inlet
        temperature of the heat transfer flow) is extracted.
    
    time_step_min : int, optional
        Simulation time step in minutes. Accepted values are: 1, 2, 3, 4,
        5, 6, 10, 12, 15, 20, 30, and 60. If not provided,
        it can be specified or modified later as an
        attribute with the same name.
    
    time_step : int, optional
        Simulation time step in seconds. Its value must
        be equivalent to one of the allowed time step
        lengths mentioned for `time_step_min`.
        If not provided, it can be specified o
        modified later as an attribute with the same name.
    
    include_solar_position : bool, optional
        Whether to include the solar position data in the yearly profiles
        (`"zenith"`, `"apparent_zenith"`, and `"azimuth"`).
        This is not necessary for standard simulations carried
        out by **SERCpy**, and it may extend initialization
        time of the object. Therefore, it defaults to `False`.
    
    Attributes
    ----------
    time_step : int
        Time step length in seconds.
    
    time_step_min : int
        Time step length in minutes.
    
    time_steps_per_year : int
        Number of time steps per year. E.g.
        with a 6-minute time step, this value would be `87600`.
    
    time_steps_per_day : int
        Number of time steps per day. E.g.
        with a 6-minute time step, this value would be `240`.
    
    time_steps_per_hour : int
        Number of time steps per hour. E.g.
        with a 6-minute time step, this value would be `10`.
    
    max_flowrate : float
        Maximum flowrate of the thermal load flow during the
        whole year (kg/s). This value might slightly differ
        from the actual value obtained when
        carrying out a simulation, since it is obtained from the
        original (minutal) dataset.
    
    min_dT : float
        Minimum difference between the
        setpoint temperature and the temperature
        of the heat transfer fluid entering
        the heating system, throughout the whole
        year (°C).
    
    max_dT : float
        Maximum difference between the
        setpoint temperature and the temperature
        of the heat transfer fluid
        entering the heating system, throughout the whole
        year (°C).
    
    fluid : :doc:`Fluid </fluids/fluid_class>`
        Heat transfer fluid that gets heated by the system.
    
    HTF : :doc:`Fluid </fluids/fluid_class>`
        Alias for `fluid`.
    
    heat_transfer_fluid : :doc:`Fluid </fluids/fluid_class>`
        Alias for `fluid`.
    
    heater : :doc:`AutomaticBoiler </devices/boiler/automatic_boiler_class>`
        Instance of :doc:`sercpy.devices.AutomaticBoiler </devices/boiler/automatic_boiler_class>`
        that was used to initialize the `DemandProfile` instance
        from which the `OperatingConditions` instance was created.
        This attribute will be `None` if no boiler
        was used to initialize the `DemandProfile`
        instance.
        
    valid_minutes : list of int
        List of the valid minutes of a clock time where a timestamp can be found.
        This depends on the time step length set by the user.
        E.g. with a time step length of 6 minutes,
        this list will be: [0, 6, 12, 18, 24, 30, 36, 42, 48, 54].
    
    time_step_assigned : bool
        Boolean value equal to `True` if the time step length has already
        been specified.
    
    Methods
    -------
    :doc:`get_conditions </operating_conditions/operating_conditions_methods/get_conditions>`
        Get a dictionary with the operating conditions
        of the system at a certain instant of the year.
        
    :doc:`to_df </operating_conditions/operating_conditions_methods/to_df>`
        Get a `pandas.DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_
        with the whole dataset stored by the object, encompassing an entire year.
        
    :doc:`find_time_step </operating_conditions/operating_conditions_methods/find_time_step>`
        Get the time step number from date and time.
    
    """
    def __init__(
            
            self, *,
            
            meteo_profile,
            demand_profile,
            time_step_min = None,
            time_step = None,
            include_solar_position = False ):
        
        self._ready = False
        self._include_solar_position = include_solar_position
        
        if not isinstance(meteo_profile, MeteoProfile):
            raise TypeError("OperatingConditions: Argument 'meteo_profile' must be a sercpy.operating_conditions.MeteoProfile instance.")
        if not isinstance(demand_profile, DemandProfile):
            raise TypeError("OperatingConditions: Argument 'demand_profile' must be a sercpy.operating_conditions.DemandProfile instance.")
        
        meteo_df = meteo_profile.get_conditions()
        
        date_times = pd.DatetimeIndex( meteo_df[ "timestamp" ] )
        
        self._minutal_profiles = { "timestamp": date_times }
        
        for column in meteo_df.columns.tolist():
            
            if column == "timestamp":
                continue
            
            self._minutal_profiles[ column ] = meteo_df[ column ].values
            
        demand_df = demand_profile.get_demand_conditions( date_times )
        
        for column in demand_df.columns.tolist():
            
            if column == "timestamp":
                continue
            
            self._minutal_profiles[ column ] = demand_df[ column ].values
        
        if time_step_min is not None and time_step is not None:
            raise TypeError("OperatingConditions: Only one of the arguments 'time_step_min' and 'time_step' must be provided.")
        
        if time_step_min is not None or time_step is not None:
            self._set_time_step( time_step_min = time_step_min, time_step = time_step )
            
        self._fluid = demand_profile.fluid
        self._heater = demand_profile.heater
            
    @property
    def time_step(self):
        "Simulation time step in seconds."
        if not self._ready:
            raise AttributeError("OperatingConditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        return self._time_step
    
    @property
    def time_step_min(self):
        "Simulation time step in minutes."
        if not self._ready:
            raise AttributeError("OperatingConditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        return self._time_step_min
    
    @time_step.setter
    def time_step(self, value):
        "Simulation time step in seconds."
        try:
            assert value.is_integer()
        except:
            raise TypeError("OperatingConditions: Attribute 'time_step' must be an integer value.")
        value = int( value )
        if value == self.time_step:
            return
        if not ( value%60 == 0 and value//60 in [ 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60 ] ):
            raise ValueError("OperatingConditions: Attribute 'time_step' (in seconds) must be one of the following values: 60, 120, 180, 240, 300, 360, 600, 720, 900, 1200, 1800, 3600.")
        self._set_time_step( time_step = value )
        
    @time_step_min.setter
    def time_step_min(self, value):
        "Simulation time step in minutes."
        try:
            assert value.is_integer()
        except:
            raise TypeError("OperatingConditions: Attribute 'time_step_min' must be an integer value.")
        value = int( value )
        if value == self.time_step_min:
            return
        if not value in [ 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60 ]:
            raise ValueError("OperatingConditions: Attribute 'time_step_min' (in minutes) must be one of the following values: 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60.")
        self._set_time_step( time_step_min = value )
    
    @property
    def time_steps_per_year(self):
        "Number of time steps per year. It is equal to the total length of the dataset stored by the object."
        if not self._ready:
            raise AttributeError("OperatingConditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        return self._time_steps_per_year
        
    @property
    def time_steps_per_day(self):
        "Number of time steps per day."
        if not self._ready:
            raise AttributeError("OperatingConditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        return self._time_steps_per_day
    
    @property
    def time_steps_per_hour(self):
        "Number of time steps per hour."
        if not self._ready:
            raise AttributeError("OperatingConditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        return self._time_steps_per_hour
    
    @property
    def max_flowrate(self):
        """
        Maximum flowrate value during the
        whole year (kg/s). This value might slightly differ
        from the actual value obtained when
        carrying out a simulation, since it is obtained from the
        original (minutal) data set.
        """
        if not hasattr( self, "_max_flowrate" ):
            self._max_flowrate = max( self._minutal_profiles[ "flowrate" ] )
        return self._max_flowrate
    
    @property
    def min_Tset(self):
        "Minimum setpoint temperature throughout the year"
        if not hasattr( self, "_min_Tset" ):
            self._min_Tset = float( np.asarray( self._minutal_profiles[ "T_set" ] ).min() )
        return self._min_Tset
    
    @property
    def max_Tset(self):
        "Maximum setpoint temperature throughout the year"
        if not hasattr( self, "_max_Tset" ):
            self._max_Tset = float( np.asarray( self._minutal_profiles[ "T_set" ] ).max() )
        return self._max_Tset
    
    @property
    def min_Tin(self):
        "Minimum inlet temperature throughout the year"
        if not hasattr( self, "_min_Tin" ):
            self._min_Tin = float( np.asarray( self._minutal_profiles[ "T_in" ] ).min() )
        return self._min_Tin
    
    @property
    def max_Tin(self):
        "Maximum inpoint temperature throughout the year"
        if not hasattr( self, "_max_Tin" ):
            self._max_Tin = float( np.asarray( self._minutal_profiles[ "T_in" ] ).max() )
        return self._max_Tin
    
    @property
    def min_dT(self):
        """
        Minimum difference between the
        setpoint temperature and the temperature
        of the heat transfer fluid entering
        the heating system, throughout the whole
        year (°C).
        """
        if not hasattr( self, "_min_dT" ):
            T_in = np.asarray( self._minutal_profiles[ "T_in" ] )
            T_set = np.asarray( self._minutal_profiles[ "T_set" ] )
            self._min_dT = float( ( T_set - T_in ).min() )
        return self._min_dT
    
    @property
    def max_dT(self):
        """
        Maximum difference between the
        setpoint temperature and the temperature
        of the heat transfer fluid
        entering the heating system, throughout the whole
        year (°C).
        """
        if not hasattr( self, "_max_dT" ):
            T_in = np.asarray( self._minutal_profiles[ "T_in" ] )
            T_set = np.asarray( self._minutal_profiles[ "T_set" ] )
            self._max_dT = float( ( T_set - T_in ).max() )
        return self._max_dT
    
    @property
    def fluid(self):
        """
        Instance of sercpy.fluids.Fluid.
        Heat transfer fluid that gets heated by the system.
        """
        return self._fluid
    
    @property
    def HTF(self):
        """
        Instance of sercpy.fluids.Fluid.
        Heat transfer fluid that gets heated by the system.
        """
        return self._fluid
    
    @property
    def heat_transfer_fluid(self):
        """
        Instance of sercpy.fluids.Fluid.
        Heat transfer fluid that gets heated by the system.
        """
        return self._fluid
    
    @property
    def heater(self):
        """
        Instance of sercpy.devices.AutomaticBoiler
        Boiler that was used to initialize the DemandProfile instance
        from which the OperatingConditions instance was created.
        """
        return self._heater
    
    @property
    def valid_minutes(self):
        """
        List of the valid minutes of a clock time where a timestamp
        can be found. This depends on the time step length set
        by the user. E.g. with a time step length of 6 minutes,
        this list will be: [0, 6, 12, 18, 24, 30, 36, 42, 48, 54].
        """
        if not self._ready:
            raise AttributeError("OperatingConditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        return self._valid_minutes
    
    @property
    def time_step_assigned(self):
        """
        Boolean value equal to `True` if the time step length has already
        been specified.
        """
        return self._ready
    
    def to_df(self):
        """
        Get the entire dataset stored by the
        `OperatingConditions` instance as a `pandas.DataFrame`.

        Returns
        -------
        df : `pandas.DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_
            DataFrame containing the data for all time steps of
            an entire year. The columns of the DataFrame have
            the same names as the keys of the dictionaries
            returned by the method `OperatingConditions.get_conditions`.

        """
        if not self._ready:
            raise AttributeError("OperatingConditions.to_df: Time steplength must be set in order to generate the dataset. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        
        return pd.DataFrame.from_dict( self._effective_profiles )
    
    @staticmethod
    def _average_azimuth( azimuth_values ):
        """
        Private static method used to correct the error induced
        by averaging azimuthal solar position values during a
        time step in which the sun passes from azimuth = 360°
        to azimuth = 0°, or viceversa. This corresponds to
        solar midday in the Southern hemisphere.
        
        Parameters
        ----------
        azimuth_values : array-like
            List of solar azimuthal values with minutal
            resolution, during one simulation time step.
            Units: Degree (°).
        
        Returns
        -------
        float
            Correct average azimuthal value,
            in degrees (0° to 360°).
        
        """
        
        azimuth_values_corrected = []
        correction_type = None
        
        assert type( azimuth_values ) in [ list, np.ndarray ] and len( azimuth_values ) >= 1
        
        if len( azimuth_values ) == 1:
            return float( azimuth_values[ 0 ] )
        
        for i in range( len( azimuth_values ) ):
            
            if i == 0:
                azimuth_values_corrected.append( azimuth_values[i] )
                continue
            
            if abs( azimuth_values[i] - azimuth_values[ i - 1] ) > 180:
                if correction_type is not None:
                    raise Exception( "OperatingConditions._average_azimuth: Discontinuity encountered twice." )
                if azimuth_values[i] < azimuth_values[ i - 1 ]:
                    correction_type = 'above_360'
                else:
                    correction_type = 'below_0'
            
            if correction_type is None:
                azimuth_values_corrected.append( azimuth_values[i] )
                continue
            
            if correction_type == 'above_360':
                azimuth_values_corrected.append( 360 + azimuth_values[i] )
            elif correction_type == 'below_0':
                azimuth_values_corrected.append( azimuth_values[i] - 360 )
            else:
                raise Exception( "OperatingConditions._average_azimuth: correction_type unknown." )
        
        avg_value = float( np.mean( azimuth_values_corrected ) )
        
        if avg_value > 360:
            return avg_value - 360
        elif avg_value < 0:
            return 360 + avg_value
        return avg_value
    
    def _set_time_step( self, *, time_step_min = None, time_step = None ):
        """
        Set the time step of an `OperatingConditions` instance.
        
        This method re-uses the dataset with minutal resolution
        constructed when initializing the `OperatingConditions`
        instance to create a new dataset with a different time resolution.
        
        This can be done for:
            
            - `OperatingConditions` instances for which
              the time step has not been defined previously.
            - `OperatingConditions` instances for which the
              time step was already defined, in order to re-define
              the time step, thus reconstructing the profiles
              that are provided to the simulations.
        
        **Only one of the parameters must be provided.**
        
        Parameters
        ----------
        time_step_min : int
            Time step in minutes. Valid values are: 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, and 60.
        time_step : int
            Time step in seconds. Its value must be
            equivalent to one of the possible time step
            lengths specified for `time_step_min`.

        Raises
        ------
        TypeError
            If the time step introduced
            cannot be interpreted as an integer.
        
        ValueError
            If the time step introduced
            is not within the allowed values.

        Returns
        -------
        None.

        """
        
        if time_step_min is not None and time_step is not None:
            raise TypeError("OperatingConditions._set_time_step: Only one of the arguments 'time_step_min' and 'time_step' must be provided.")
        if time_step_min is None and time_step is None:
            raise TypeError("OperatingConditions._set_time_step: No time step argument was provided.")
        
        if time_step_min is not None:
            
            try:
                assert time_step_min.is_integer()
            except AttributeError:
                raise TypeError(f"OperatingConditions: Argument 'time_step_min' could not be interpreted as a number. Value type: { type( time_step_min ) }.")
            except AssertionError:
                raise ValueError("OperatingConditions: Argument 'time_step_min' must be an integer value.")
            
            time_step_min = int( time_step_min )
            if not time_step_min in [ 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60 ]:
                raise ValueError("OperatingConditions._set_time_step: Argument 'time_step_min' must be one of the allowed values: 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, and 60.")
                
        if time_step is not None:
            
            try:
                assert time_step.is_integer()
            except AttributeError:
                raise TypeError(f"OperatingConditions: Argument 'time_step' could not be interpreted as a number. Value type: { type( time_step ) }.")
            except AssertionError:
                raise ValueError("OperatingConditions: Argument 'time_step' must be an integer value.")
            
            time_step = int( time_step )
            
            if not ( time_step%60 == 0 and time_step//60 in [ 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60 ] ):
                raise ValueError("OperatingConditions: Argument 'time_step' (seconds) must be equivalent to an integer number of minutes within the allowed values: 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, and 60.")
            
            time_step_min = time_step//60
        
        self._effective_profiles = { "timestamp": [ self._minutal_profiles[ "timestamp" ][ i ] for i in range( 0, 525600, time_step_min ) ] }
        
        for key in self._minutal_profiles:
            
            if key == "timestamp":
                continue
            
            if ( not self._include_solar_position ) and key in [ "azimuth", "zenith", "apparent_zenith" ]:
                continue
            
            if key == "azimuth":
                self._effective_profiles[ key ] = [ self._average_azimuth( self._minutal_profiles[ key ][ initial_minute : initial_minute + time_step_min ] ) for initial_minute in range( 0, 525600, time_step_min ) ]
            else:
                self._effective_profiles[ key ] = self._minutal_profiles[ key ].reshape(-1, time_step_min).mean(axis=1).astype(float).tolist()
        
        self._time_step_min = time_step_min
        self._time_steps_per_year = len( self._effective_profiles[ "timestamp" ] )
        assert self._time_steps_per_year%365 == 0
        assert self._time_steps_per_year%8760 == 0
        self._time_steps_per_day = self._time_steps_per_year//365
        self._time_steps_per_hour = self._time_steps_per_year//8760
        
        self._time_step = self._time_step_min * 60
        
        self._valid_minutes = [ 60 * i // self._time_steps_per_hour for i in range( self._time_steps_per_hour ) ]
        
        self._ready = True
        
    def find_time_step( self, month, day, hour, minute ):
        """
        Get the time step number
        corresponding to a certain date and time.

        Parameters
        ----------
        month : int
            Number of the month. Valid range: `1` to `12`.
        
        day : int
            Number of the day within the 
            specified month. The valid range
            goes from `1` to the
            number of days of the month.
        
        hour : int
            Hour of the day. Valid range: `0` to `23`.
        
        minute : int
            Minute of the hour. Valid range: `0` to `59`.
            
        Raises
        ------
        AttributeError
            If the simulation time step
            has not been defined by the user
            yet.
        
        sercpy.operating_conditions.NonValidMinute
            A `SERCpy` exception raised when the clock time provided
            does not appear in the object's dataset. This can happen when
            the time resolution of the dataset, which is defined by the
            time step length specified by the user, is less than one minute.
        
        Returns
        -------
        int
            Integer number between `0`
            and `time_steps_per_year - 1`,
            defining the time step number
            to which the date and time provided
            corresponds.
        
        """
        
        if not self._ready:
            raise AttributeError("OperatingConditions.find_time_step: Time step length must be set in order to generate the dataset. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        
        try:
            assert all( [ variable.is_integer() for variable in [ month, day, hour, minute ] ] )
        except:
            raise TypeError("OperatingConditions.find_time_step: All arguments (month, day, hour, and minute) must be integers.")
            
        month = int( month )
        day = int( day )
        hour = int( hour )
        minute = int( minute )
            
        if not ( month >= 1 and month <= 12 ):
            raise ValueError("OperatingConditions.find_time_step: Argument 'month' is not within the allowed range: 1 <= month <= 12.")
        max_day = [ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 ][ month - 1 ]
        if not ( day >= 1 and day <= max_day ):
            raise ValueError(f"OperatingConditions.find_time_step: Argument 'day' is not within the allowed range for the month specified: 1 <= day <= {max_day}.")
        if not ( hour >= 0 and hour <= 23 ):
            raise ValueError("OperatingConditions.find_time_step: Argument 'hour' is not within the allowed range: 0 <= hour <= 23.")
        if not ( minute >= 0 and minute <= 59 ):
            raise ValueError("OperatingConditions.find_time_step: Argument 'minute' is not within the allowed range: 0 <= minute <= 59.")
        
        if not minute in self._valid_minutes:
            raise NonValidMinute(f"OperatingConditions.find_time_step: Argument 'minute' must be one of the allowed values: {self._valid_minutes}.")
        
        date_times = pd.DatetimeIndex( self._effective_profiles[ "timestamp" ] )
        
        ts = pd.Timestamp(
            
            year = date_times[0].year, month = month, day = day,
            hour = hour, minute = minute, tz = date_times.tz, )
        
        try:
            loc = date_times.get_loc( ts )
        except KeyError:
            raise Exception("OperatingConditions.find_time_step: Datetime provided could not be found in the dataset. This may be due to time changes due to daylight saving time.")
        
        if isinstance(loc, (int, np.integer)):   # unique match
            return int(loc)
        if isinstance(loc, slice):               # duplicates next to each other (sorted index)
            return loc.start
        return int( np.argmax(loc) )               # boolean mask (unsorted index): first True
        
    def get_conditions( self, time_step_number ):
        """
        Method to retrieve the operating conditions
        for a specific moment. The instant in time
        is specified as an index within the yearly profile.
        
        Parameters
        ----------
        time_step_number : int
            Time step number for which the conditions will be
            returned. The number is interpreted as an index
            within the entire yearly profile. Thus, the standard
            numbering goes from 0 to the number of time steps
            per year minus one. Nevertheless, numbers out of
            this range are valid as well; in this case,
            the conditions returned become cyclic.
        
        Returns
        -------
        dict
            Dictionary containing the values of
            the system's operating conditions.
            The keys within the dictionary have the
            same names as the data returned by the
            MeteoProfile and the DemandProfile instances.
            **Warning:** The solar position data (zenith and azimuth)
            is by default **not** accessible with this method.
            To change this, see `inlcude_solar_position`
            in the initialization arguments of the class.
        
        """
        
        try:
            assert time_step_number.is_integer()
        except AttributeError:
            raise TypeError(f"OperatingConditions: Argument 'time_step_number' could not be interpreted as a number. Value type: { type( time_step_number ) }.")
        except AssertionError:
            raise ValueError("OperatingConditions: Argument 'time_step_number' must be an integer value.")
        
        if not self._ready:
            raise NoTimeStepError("OperatingConditions.get_conditions: Time step length has not been set yet. This can be done by assigning either of the attributes 'time_step' (in seconds) or 'time_step_min' (in minutes).")
        
        time_step_number = int( time_step_number )
        
        time_step_number = time_step_number%self._time_steps_per_year
        
        result = {}
        
        for key in self._effective_profiles:
            
            if key == "timestamp":
                result[ key ] = self._effective_profiles[ key ][ time_step_number ]
            else:
                result[ key ] = float( self._effective_profiles[ key ][ time_step_number ] )
        
        result[ 'time_step' ] = self._time_step
        result[ 'fluid' ] = self._fluid
        
        return result