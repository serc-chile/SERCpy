# -*- coding: utf-8 -*-
"""
Created on Mon Aug 17 22:08:31 2026

@author: Adrian Riebel Brummer
"""

from .core import month_days
from pathlib import Path
import requests
import json
import pandas as pd
from datetime import datetime
import numpy as np
from pvlib.solarposition import get_solarposition
from .config import get_api_key
from .units import convert_units, get_unit_types
from timezonefinder import timezone_at
import warnings
from zoneinfo import ZoneInfo

class TMYError(Exception):
    pass

class TimeZoneError(Exception):
    pass

class OutOfChileError(Exception):
    pass

class FileFormatError(Exception):
    pass

class LocationNeeded(Exception):
    pass

class MeteoProfile:
    """
    Class that imports, computes and stores the
    meteorological conditions during an entire year, on a certain location.
    
    The class is meant to work with TMY (typical meteorological year)
    data. Time resolutions accepted for user-provided data range
    from 1 minute (maximal resolution) to 1 hour (minimal resolution).
    
    For simulations within the Chilean territory, the class is able to
    automatically download TMY data, provided that the user owns an API key for
    `Ministry of Energy's "Renewable Energies API" <https://api.minenergia.cl/>`__.
    
    The class works for any location on the planet; however, for places
    outside Chile, the user must provide the meteorological data.
    The time zone is automatically inferred from the location, unless
    manually provided by the user; this includes eventual
    time changes due to daylight saving time.
    
    It is strongly recommended to follow the :doc:`tutorial on the use
    of this class </operating_conditions/MeteoProfile_tutorial>` for some examples
    on how to construct the instances and get results from them. 
    
    **The first two parameters can be passed as positional parameters, all the
    others are keyword-only.**
    
    Parameters
    ----------
    latitude : float, optional
        Latitude of the location where the
        simulation will be carried out (degree).
        Positive values correspond to the Northern Hemisphere.
        Valid range: `-90 <= latitude <= 90`. This paramter is required when
        **(1)** the user provides a "standard" csv file,
        and **(2)** the meteorological dataset
        is downloaded internally by the class
        instance from `Ministry of Energy's
        "Renewable Energies API" <https://api.minenergia.cl/>`_.
        See the :doc:`tutorial on this class
        </operating_conditions/MeteoProfile_tutorial>` for more details on the
        available ways of acquiring the meteorological data.
    
    longitude : float, optional
        Longitude of the location where
        the simulation will be carried out (degree).
        Positive values correspond to the Eastern Hemisphere.
        Valid range: `-180 <= longitude <= 180`.
        The conditions for this parameter being required
        are the same as for `latitude`.
    
    ground_albedo : float, optional
        Irradiance fraction reflected by
        the ground. If not provided, it defaults to 0.2.
    
    api_key : str, optional
        User's API key for `Ministry of
        Energy's "Renewable Energies API" <https://api.minenergia.cl/>`__.
        Only needed when no data file
        is provided by the user.
        An alternative to providing this argument
        is :ref:`using the function config.set_api_key <apy_key_storing>`
        to store the key permanently.
    
    tmy_file_path : str, optional
        Path of the user-provided csv data file. If the file only contains a plain
        data table, then the next parameters, up to `elevation_units`, may be
        needed by the user. This type of file will be called "standard csv file"
        in the next descriptions. If the file is formatted according to the
        `Solar Explorer <https://solar.minenergia.cl/inicio>`_ standard or the
        `SAM <https://sam.nlr.gov/>`_ standard, this information is contained within the file,
        and those parameters can therefore be skipped. See more information on the
        accepted file formats in the
        :doc:`tutorial on this class </operating_conditions/MeteoProfile_tutorial>`.
    
    tmy_utc_offset : str, optional
        UTC offset of the data in the csv file provided by the user.
        Only needed for standard csv files. If not provided, this parameter
        will be inferred from the location; however, this can
        lead to large errors.
    
    sep : str, optional
        Same effect as in the function
        `pandas.read_csv <https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html>`__.
        Only considered when a standard csv file
        is provided by the user. If not provided,
        it defaults to `","`.
    
    irradiance_units : str, optional
        Units in which irradiance is expressed in the csv file.
        Only considered when a standard csv file is provided
        by the user. If not provided, 'W/m2' is assumed.
        See :doc:`/units/units`.
    
    temp_units : str, optional
        Units in which ambient temperature is expressed in the
        csv file. Only considered when a standard csv file
        is provided by the user. If not provided, '°C'
        is assumed. See :doc:`/units/units`.
        
    T_units : str, optional
        Alias for `temp_units`.
    
    elevation : float, optional
        Terrain elevation of the place where the TMY is taken from.
        It is used to compute the atmospheric pressure
        in that location. Only considered when a standard csv file
        is provided by the user. If not provided, the value `0` is assumed.
    
    elevation_units : str, optional
        Units in which elevation is being provided.
        Only considered when a standard csv file
        is provided by the user.
        If not provided, `"m"` is assumed. See :doc:`/units/units`.
    
    tz : str, optional
        Name of the time zone corresponding to the location;
        e.g. `"America/New_York"`; `"America/Santiago"`.
        This argument is most likely unncesessary since
        the time zone is automatically determined from
        the location, unless it is provided.
    
    time_zone : str, optional
        Alias for tz.
    
    solar_field : :doc:`SolarField </devices/solar/solar_field_class>`
        Instance of `sercpy.solar.SolarField` that is used to compute the
        plane of array-, IAM correction factor data. The is needed for
        carrying out simulations with `SolarField` instances.
        If the `SolarField` instance is not provided at initialization,
        the same data just mentioned can be computed thereafter with the method
        `MeteoProfile.compute_poa_irradiance`.
        
    Attributes
    ----------
    elevation : float
        Terrain elevation in the location
        where the simulation is carried out, in meters.
    
    atmospheric_pressure : float
        Atmoshperic pressure computed
        for the location, in Pa.
        
    tz : str
        Time zone name used by the MeteoProfile
        instance. Unless provided by the user,
        it is determined internally based on the location.
    
    time_zone : str
        Alias for `tz`.
    
    tmy_utc_offset : float
        UTC offset of the TMY (typical meteorological year) data,
        in hours. This value should be provided by the user when
        a standard csv file is provided as data source (see initialization
        parameters of the class).
    
    ground_albedo : float
        Albedo of the ground, i.e., irradiance fraction
        reflected by it. The fraction is expressed
        as a decimal value in the range 0 - 1.
    
    solar_field : :doc:`SolarField </devices/solar/solar_field_class>`
        Object used to compute the plane-of-array irradiance, IAM factors,
        and self-shading effects. Only available if provided during
        initialization, or if the method `compute_poa_irradiance`
        has been called after initialization.
        
    Methods
    -------
    
    :doc:`MeteoProfile.get_conditions </operating_conditions/meteo_profile_methods/get_conditions>`
        Get the meteorological conditions
        for a certain instant or time period.
    
    :doc:`MeteoProfile.compute_poa_irradiance </operating_conditions/meteo_profile_methods/compute_poa_irradiance>`
        Compute the conditions relative to a specific solar field.
    
    :doc:`MeteoProfile.download_tmy </operating_conditions/meteo_profile_methods/download_tmy>`
        Download a TMY profile within the Chilean territory.
    
    :doc:`MeteoProfile.get_timezone </operating_conditions/meteo_profile_methods/get_timezone>`
        Determine the time zone to which a location corresponds.
    
    :doc:`MeteoProfile.is_Chile </operating_conditions/meteo_profile_methods/is_Chile>`
        Determine whether a certain location lies within the Chilean territory.
    
    :doc:`MeteoProfile.altitude_to_pressure </operating_conditions/meteo_profile_methods/altitude_to_pressure>`
        Compute the atmoshperic pressure from the altitude.
        
    """
    
    def __init__(
            
            self,
            
            latitude = None,
            longitude = None,
            
            *,
            
            ground_albedo = None,
            
            api_key = None,
            
            tmy_file_path = None,
            tmy_utc_offset = None,
            sep = None,
            
            irradiance_units = None,
            temp_units = None,
            T_units = None,
            
            elevation = None,
            elevation_units = None,
            
            solar_field = None,
            
            tz = 'auto',
            time_zone = 'auto' ):
        
        self.irradiance_columns = [ 
            
            'GHI', 'DNI', 'DHI',
            'irradiance_first_row', 'irradiance_shadeable_rows' ]
        
        self.temp_columns = [ 'Tamb', 'Tmains' ]
        
        self.angle_columns = [ 'azimuth', 'zenith', 'apparent_zenith',
                               'aoi', 'aoi_l', 'aoi_t' ]
        
        # If latitude and longitude are provided
        if latitude is not None or longitude is not None:
            
            if latitude is None or longitude is None:
                raise ValueError("MeteoProfile: latitude and longitude must be provided together.")
            
            self._latitude = self._validate_argument( "latitude", latitude )
            self._longitude = self._validate_argument( "longitude", longitude )
        
        # Else, it is expected that tmy_file_path is provided and that the file specifies the location.
        # Hence, it is necessary that the file has a format known to the platform ("solar_explorer" or "SAM")
        else:
            
            if tmy_file_path is None:
                raise ValueError("Class MeteoProfile: A meteorological data file must be provided if no location is provided.")
            
            self._latitude = None
            self._longitude = None
            
        self._ground_albedo = self._validate_argument("ground_albedo", ground_albedo)
        if self._ground_albedo is None:
            self._ground_albedo = 0.2
        
        self._api_key = self._validate_argument("api_key", api_key)
        
        self._tmy_file_path = self._validate_argument("tmy_file_path", tmy_file_path)
        
        self._tmy_utc_offset = self._validate_argument("tmy_utc_offset", tmy_utc_offset)
        
        self._sep = self._validate_argument( "sep", sep )
        
        self._irradiance_units = self._validate_argument( "irradiance_units", irradiance_units )
        
        if temp_units is not None and T_units is not None and temp_units != T_units:
            raise TypeError("Class MeteoProfile: Only one of the arguments 'temp_units' and 'T_units' must be provided.")
        elif temp_units is not None:
            self._temp_units = self._validate_argument( "temp_units", temp_units )
        elif T_units is not None:
            self._temp_units = self._validate_argument( "temp_units", T_units )
        else:
            self._temp_units = None
        
        elevation = self._validate_argument( "elevation", elevation )
        elevation_units = self._validate_argument( "elevation_units", elevation_units )
        
        if elevation is not None and elevation_units is not None:
            self._elevation = convert_units( elevation, elevation_units, 'm' )
        elif elevation is not None:
            self._elevation = elevation
        else:
            self._elevation = 0
        
        if tz != "auto" and time_zone != "auto" and tz != time_zone:
            raise ValueError("Class MeteoProfile: Argument 'time_zone' is an alternative name for 'tz'. Both arguments cannot be provided together.")
        elif tz != "auto":
            self._tz = self._validate_argument( "tz", tz )
        elif time_zone != "auto":
            self._tz = self._validate_argument( "time_zone", time_zone )
        else:
            self._tz = "auto"
        
        self._import_meteo_data()
        
        self._compute_T_mains_Profile()
        
        if solar_field is not None:
            self.compute_poa_irradiance( solar_field )
            
    @property
    def elevation(self):
        """
        Terrain elevation in the location where
        the simulation is carried out, in meters.
        """
        return self._elevation

    @property
    def atmospheric_pressure(self):
        """
        Atmoshperic pressure
        computed for the location, in Pa.
        """
        return self._atmospheric_pressure
    
    @property
    def tz(self):
        """
        Time zone name used by the MeteoProfile instance.
        Unless provided by the user, it is determined
        internally based on the location.
        """
        return self._tz
    
    @property
    def time_zone(self):
        """
        Time zone name used by the MeteoProfile instance.
        Unless provided by the user, it is
        determined internally based on the location.
        """
        return self._tz
    
    @property
    def tmy_utc_offset(self):
        """
        UTC offset of the TMY (typical meteorological year) data,
        in hours. This value should be provided by the user when
        a standard csv file is provided as data source (see initialization
        parameters of the class).
        """
        return self._tmy_utc_offset
    
    @property
    def ground_albedo(self):
        """
        Albedo of the ground, i.e., irradiance fraction
        reflected by it. The fraction is
        expressed as a decimal value in the range 0 - 1.
        """
        return self._ground_albedo
    
    @property
    def solar_field(self):
        """
        Object used to compute the plane-of-array irradiance,
        IAM factors, and self-shading effects. Only available
        if provided during initialization, or if the method
        `compute_poa_irradiance` has been called after initialization.
        """
        return self._solar_field
    
    def _import_solar_explorer_file( self ):
        """
        Private method to import a file that has been previously
        identified as having been generated by `Chilean Ministry of Energy's
        "Solar Energy Explorer <https://solar.minenergia.cl/inicio>`_  
        
        Raises
        ------
        FileFormatError
            If the expected data cannot be retrieved from the file.
        
        Returns
        -------
        None.
        
        """
        
        tmy_file_path = self._tmy_file_path
        
        with open( tmy_file_path ) as file:
            
            line_counter = 0
            while (line := file.readline()):
                line_counter += 1
                if line_counter < 12:
                    continue
                line_list = line.rstrip("\n").split(',')
                if line_counter == 12:
                    if not line_list[0] == 'LATITUD':
                        raise FileFormatError("MeteoProfile._import_solar_explorer_file: 'LATITUD' not encountered in line 12 of the file.")
                    try:
                        latitude = float( line_list[1] )
                    except:
                        raise FileFormatError("MeteoProfile._import_solar_explorer_file: latitude could not be read in line 12 of the file.")
                if line_counter == 13:
                    if not line_list[0] == 'LONGITUD':
                        raise FileFormatError("MeteoProfile._import_solar_explorer_file: 'LONGITUD' not encountered in line 13 of the file.")
                    try:
                        longitude = float( line_list[1] )
                    except:
                        raise FileFormatError("MeteoProfile._import_solar_explorer_file: latitude could not be read in line 13 of the file.")
                if line_counter == 14:
                    if not line_list[0] == 'ALTURA':
                        raise FileFormatError("MeteoProfile._import_solar_explorer_file: 'ALTURA' not encountered in line 14 of the file.")
                    try:
                        elevation = float( line_list[1] )
                    except:
                        raise FileFormatError("MeteoProfile._import_solar_explorer_file: elevation could not be read in line 14 of the file.")
                    break
            
        df = pd.read_csv( tmy_file_path, skiprows = 41 )
        
        try:
            df = df.filter( [ 'ghi','dni','difh','temp' ] )
            df = df.rename( columns = {
                
                'ghi': 'GHI',
                'dni': 'DNI',
                'difh': 'DHI',
                'temp': 'Tamb',
                
                } )
        except:
            raise FileFormatError("MeteoProfile._import_solar_explorer_file: Solar Explorer file could not be processed.")
            
        if len( df ) != 8760:
            raise FileFormatError("MeteoProfile._import_solar_explorer_file: TMY data file is expected to have 8760 rows.")
            
        utc_offset = -4
        
        self._latitude = latitude
        self._longitude = longitude
        self._elevation = elevation
        self._tmy_utc_offset = utc_offset
        self._df_tmy = df
    
    def _import_SAM_file( self ):
        """
        Private method to import a file that
        has been previously identified as
        being built in accordance to the
        `System Advisor Model (SAM) <https://sam.nlr.gov/>`_ standard. 
        
        Raises
        ------
        FileFormatError
            If the expected data cannot be retrieved from the file.
        
        Returns
        -------
        None.
        
        """
        
        tmy_file_path = self._tmy_file_path
        
        with open( tmy_file_path ) as file:
            
            line_counter = 0
            while (line := file.readline()):
                line_counter += 1
                if line_counter == 1:
                    continue
                line_list = line.rstrip("\n").split(',')
                try:
                    latitude, longitude, utc_offset, elevation = float( line_list[ 5 ] ), float( line_list[ 6 ] ), float( line_list[ 7 ] ), float( line_list[ 8 ] )
                except:
                    raise FileFormatError("MeteoProfile._import_SAM_file: Metadata could not be extracted from file (latitude, longitude, utc_offset, elevation).")
                break
            
        df = pd.read_csv( tmy_file_path, skiprows = 2 )
        
        try:
            df = df.filter( [ 'GHI','DNI','DHI','Tdry' ] )
            df = df.rename( columns = { 'Tdry': 'Tamb', } )
        except:
            raise FileFormatError("MeteoProfile._import_SAM_file: SAM-formatted file could not be processed.")
            
        self._latitude = latitude
        self._longitude = longitude
        self._elevation = elevation
        self._tmy_utc_offset = utc_offset
        self._df_tmy = df
    
    @staticmethod
    def _data_length_to_datetimes(
            
            data_length,
            tz = None ):
        """
        Static method that takes the length of the data and
        generates a `pandas.DatetimeIndex <https://pandas.pydata.org/docs/reference/api/pandas.DatetimeIndex.html>`_
        that defines the instant of the year to which each data sample corresponds.
        
        If the length of the data equals 8760, it can be inferred that
        the data has hourly resolution; hance, the first
        data sample corresponds to January 1st at 00:30;
        the second sample corresponds to January 1st at 01:30,
        and so on. The last data sample
        corresponds to December 31 at 23:30.
        
        The same applies to other time
        resolutions (from 1-minute to 60-minute resolution).

        Parameters
        ----------
        data_length : int
            Length of the data, or number of data samples. 
        tz : str, optional
            Time zone to produce the pandas.DatetimeIndex instance.
            It is expected to be an UTC offset, and not
            a time zone that may involve daylight saving time.

        Raises
        ------
        ValueError
            If the length of the data file
            is not within the accepted values.

        Returns
        -------
        date_times : pandas.DatetimeIndex
            DatetimeIndex containing the
            instants to which each data sample corresponds.

        """
        
        # Allowed df lengths:
            # 8760 -> 1 hr per value -> first value after 30 min
            # 8760*2 -> 1/2 hr per value -> first value after 15 min
            # 8760*3 -> 1/3 hr per value -> first value after 10 min
            # 8760*4 -> 1/4 hr per value -> first value after 7 min   30 sec
            # 8760*5 -> 1/5 hr per value -> first value after 6 min
            # 8760*6 -> 1/6 hr per value -> first value after 5 min
            # 8760*10 -> 1/10 hr per value -> first value after 3 min
            # 8760*12 -> 1/12 hr per value -> first value after 2 min 30 sec
            # 8760*15 -> 1/15 hr per value -> first value after 2 min
            # 8760*20 -> 1/20 hr per value -> first value after 1 min 30 sec
            # 8760*30 -> 1/30 hr per value -> first value after 1 min
            # 8760*60 -> 1/60 hr per value -> first value after       30 sec
        
        if data_length in [ 8760*factor for factor in [ 1, 2, 3, 5, 6, 10, 15, 30 ] ]:
            
            factor = data_length//8760
            assert 30%factor == 0
            first_minute = 30//factor
            last_minute = 60 - first_minute
            
            dt_start = datetime( year = 2025, month = 1, day = 1, hour = 0, minute = first_minute, second = 0 )
            dt_end = datetime( year = 2025, month = 12, day = 31, hour = 23, minute = last_minute, second = 0 )
            
        elif data_length == 8760*4:
            
            dt_start = datetime( year = 2025, month = 1, day = 1, hour = 0, minute = 7, second = 30 )
            dt_end = datetime( year = 2025, month = 12, day = 31, hour = 23, minute = 52, second = 30 )
        
        elif data_length == 8760*12:
            
            dt_start = datetime( year = 2025, month = 1, day = 1, hour = 0, minute = 2, second = 30 )
            dt_end = datetime( year = 2025, month = 12, day = 31, hour = 23, minute = 57, second = 30 )
        
        elif data_length == 8760*20:
            
            dt_start = datetime( year = 2025, month = 1, day = 1, hour = 0, minute = 1, second = 30 )
            dt_end = datetime( year = 2025, month = 12, day = 31, hour = 23, minute = 58, second = 30 )
        
        elif data_length == 8760*60:
            
            dt_start = datetime( year = 2025, month = 1, day = 1, hour = 0, minute = 0, second = 30 )
            dt_end = datetime( year = 2025, month = 12, day = 31, hour = 23, minute = 59, second = 30 )
        
        else:
            
            raise ValueError("MeteoProfile._data_length_to_datetimes: Length of DataFrame must be consistent with one year of data with one of the following time resolutions in minutes: 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60.")
        
        date_times = pd.date_range( dt_start, dt_end, periods = data_length, inclusive = 'both', tz = tz )
        
        return date_times
    
    @staticmethod
    def utc_offset_num_to_str( offset_num: float ) -> str:
        """
        Static method that converts a numeric
        value to a string with the format 'UTC+hh:mm'
        
        E.g. this method converts the floating
        point value -4.5 to the string 'UTC-04:30'

        Parameters
        ----------
        offset_num : float
            UTC offset in hours. Valid range: -12 to +14.

        Raises
        ------
        ValueError
            If the input is not covnertible to float,
            or if it is not within the allowed range.

        Returns
        -------
        str
            UTC offset name with the format 'UTC+hh:mm' or
            'UTC-hh:mm'. If the introduced value is zero,
            the returned value is simply 'UTC'.

        """
        try:
            offset_num = float( offset_num )
        except TypeError:
            try:
                offset_num = str( offset_num )
            except:
                raise ValueError("MeteoProfile.utc_offset_num_to_str: offset_num must be convertible to type 'float', or any time zone name as string.")
            return offset_num
        
        if not ( offset_num >= -12 and offset_num <= 14 ):
            raise ValueError("MeteoProfile.utc_offset_num_to_str: offset_num must be a value larger to or equal to -12 and smaller than or equal to 14.")
        
        if offset_num == 0:
            return 'UTC'
        
        elif offset_num > 0:
            utc_sign = '+'
        
        elif offset_num < 0:
            utc_sign = '-'
            offset_num = abs( offset_num )
            
        h = int( offset_num )
        m = int( np.round( (offset_num - h)*60 ) )
        
        if h == 0 and m == 0:
            return 'UTC'
        
        return 'UTC' + utc_sign + '0'*( h < 10 ) + str( h ) + ':' + '0'*( m < 10 ) + str( m )
    
    @staticmethod
    def get_utc_offset( timezone = None, latitude = None, longitude = None, month = None ):
        """
        Get the UTC offset of a place
        or time zone, in hours.
        
        This method receives either a time zone
        name (argument `timezone`), or a location,
        which is provided with the
        arguments `latitude` and `longitude`.
        
        If a time zone is provided, an
        eventual location provided
        will simply be ignored.
        
        The UTC offset is computed at 00:00 on
        the 1st of the month provided as
        argument `month` (integer from 1 to 12).
        The UTC offset could be the same the
        whole year, but it could also be the case
        that daylight saving time is
        observed in the time zone introduced.
        In this case, the argument `month` becomes relevant.
        
        If no month is provided, the UTC offset in winter
        is returned. In the northern hemisphere, this
        amounts to setting `month` to 1; in
        the southern hemisphere, `month` is set
        to 7 (this is done automatically if`month` is not provided).

        Parameters
        ----------
        timezone : str, optional
            Time zone name. Not needed if
            `latitude` and `longitude` are provided.
        
        latitude : float, optional
            Latitude of the location,
            in degrees. Not needed if
            `timezone` is located.
        
        longitude : float, optional
            Longitude of the location,
            in degrees. Not needed if
            `timezone` is located.
        
        month : int, optional
            Number of the month on which the
            offset will be returned. The offset
            is computed at 00:00 on the 1st
            of the month introduced. If not
            provided, January is assumed in
            the northern hemisphere,
            and July in the southern hemisphere.

        Returns
        -------
        offset_hours : float
            UTC offset in hours.
        
        """
        
        if timezone is None:
            if latitude is None or longitude is None:
                raise ValueError("MeteoProfile.get_utc_offset: Latitude and longitude must be provided if no timezone is provided.")
            timezone = timezone_at(lng = longitude, lat = latitude)
        
        if month is None:
            if latitude >= 0:
                month = 1
            else:
                month = 7
        
        dt = datetime( year = 2025, month = month, day = 1, hour = 0, minute = 0, second = 0, tzinfo = ZoneInfo(timezone) )
        
        offset_seconds = int( dt.utcoffset().total_seconds() )
        
        if offset_seconds%3600 == 0:
            offset_hours = offset_seconds//3600
        else:
            offset_hours = offset_seconds/3600
        
        return offset_hours
    
    def _complete_irradiance_data( self ):
        """
        Private method to fill missing irradiance columns.
        
        Provided that the data file specified
        by the user contains at least two of
        the three expected irradiance components
        (GHI, DNI, DHI), this method fills,
        the missing column considering the formula:
            
            GHI = DNI cos( z ) + DHI
            
        Where z is the zenithal angle of the solar position.

        Returns
        -------
        None.

        """
        
        df = self._df_tmy
        latitude = self._latitude
        longitude = self._longitude
        utc_offset  = self._tmy_utc_offset
        
        columns = df.columns.tolist()
        
        if 'GHI' in columns and 'DNI' in columns and 'DHI' in columns:
            
            return
        
        if latitude is None or longitude is None:
            raise LocationNeeded("MeteoProfile._complete_irradiance_data: Latitude and longitude are needed when one of the irradiance columns is missing (GHI, DNI, DHI).")
        
        if not any( [
                
                'GHI' in columns and 'DNI' in columns,
                'DNI' in columns and 'DHI' in columns,
                'GHI' in columns and 'DHI' in columns,
                
                ] ):
            
            raise ValueError("MeteoProfile._complete_irradiance_data: At least two irradiance columns have to be present in the DataFrame from the three: GHI, DNI, DHI.")
        
        tz = self.utc_offset_num_to_str( utc_offset )
        
        date_times = self._data_length_to_datetimes( len( df ), tz = tz )
        
        zenith_list = get_solarposition(date_times, latitude, longitude)[ 'apparent_zenith' ].astype(float).tolist()
        zenith_list_rad = ( (np.pi/180)*np.array(zenith_list) ).astype( float ).tolist()
        
        assert len( zenith_list ) == len( df )
        
        # GHI = DNI cos(z) + DHI
        if 'GHI' in columns and 'DNI' in columns:
            GHI_list = df[ 'GHI' ].values.astype(float).tolist()
            DNI_list = df[ 'DNI' ].values.astype(float).tolist()
            DHI_list = []
            
            for i in range( len( GHI_list ) ):
                if zenith_list[i] > 90:
                    DHI_list.append( GHI_list[i] )
                else:
                    DHI_list.append( max( [ GHI_list[i] - DNI_list[i]*float( np.cos( zenith_list_rad[i] ) ) , 0 ] ) )
                    
            df[ 'DHI' ] = DHI_list
            
        elif 'DNI' in columns and 'DHI' in columns:
            DNI_list = df[ 'DNI' ].values.astype(float).tolist()
            DHI_list = df[ 'DHI' ].values.astype(float).tolist()
            GHI_list = []
            
            for i in range( len( DNI_list ) ):
                if zenith_list[i] > 90:
                    GHI_list.append( DHI_list[i] )
                else:
                    GHI_list.append( DNI_list[i]*float( np.cos( zenith_list_rad[i] ) ) + DHI_list[i] )
                    
            df[ 'GHI' ] = GHI_list
                    
        elif 'GHI' in columns and 'DHI' in columns:
            GHI_list = df[ 'GHI' ].values.astype(float).tolist()
            DHI_list = df[ 'DHI' ].values.astype(float).tolist()
            DNI_list = []
            
            for i in range( len( GHI_list ) ):
                if zenith_list[i] > 85:
                    DNI_list.append( 0 )
                else:
                    DNI_list.append( max( [ GHI_list[i] - DHI_list[i] , 0 ] )/float( np.cos( zenith_list_rad[i]) ) )
                    
            df[ 'DNI' ] = DNI_list
            
        else:
            
            raise Exception("MeteoProfile._complete_irradiance_data: Unable to complete missing irradiance columns.")
        
        self._df_tmy = df
    
    def _import_standard_file( self ):
        """
        Private method that imports a standard csv data file.
        
        "Standard" means that the file does
        not have the format of `Chilean Ministry of Energy's
        "Solar Explorer" <https://solar.minenergia.cl/>`_ TMY files,
        nor the format expected by the `SAM software <https://sam.nlr.gov/>`_.
        
        Raises
        ------
        FileFormatError
            If the expected data cannot be extracted from the file.
            
        Returns
        -------
        None.
        
        """
        
        tmy_file_path = self._tmy_file_path
        sep = self._sep
        
        if sep is None:
            sep = ','
            
        try:
            df = pd.read_csv( tmy_file_path, sep = sep, )
        except:
            raise TypeError("MeteoProfile: Data file failed to be imported.")
        
        df_columns = df.columns.tolist()
        
        if len( df_columns ) == 1:
            raise ValueError("MeteoProfile: Imported dataset has only one column. The column separator (parameter 'sep', default: ',') may need to be adjusted.")
        
        if not 'Tamb' in df_columns:
            raise KeyError("MeteoProfile: Column 'Tamb' was not found in the imported data.")
        
        if sum( [ irradiance_name in df_columns for irradiance_name in [ 'GHI', 'DNI', 'DHI' ] ] ) < 2:
            raise ValueError("MeteoProfile: At least two of three irradiance columns have be present in the dataset: 'GHI', 'DNI', 'DHI'.")
        
        columns_to_keep = [ 'Tamb' ] + [ irradiance_name for irradiance_name in [ 'GHI', 'DNI', 'DHI' ] if irradiance_name in df_columns ]
        
        df = df.filter( columns_to_keep )
        
        self._df_tmy = df
    
    def _import_meteo_data( self ):
        """
        Private method that loads the TMY data,
        either by calling `"API Energias Renovables" <https://api.minenergia.cl/>`_
        from the `Ministry of Energy of Chile <https://www.energia.gob.cl/>`_,
        or by loading a csv file provided by the user.
        
        The user-provided csv file can either be generated by
        `Ministry of Energy's
        "Solar Explorer" <https://solar.minenergia.cl/inicio>`_,
        or have the format expected by the
        `SAM software <https://sam.nlr.gov/>`_,
        or be a standard csv file.
        
        Returns
        -------
        None.
        
        """
        
        latitude = self._latitude
        longitude = self._longitude
        api_key = self._api_key
        tmy_file_path = self._tmy_file_path
        irradiance_units = self._irradiance_units
        temp_units = self._temp_units
        
        if tmy_file_path is None:
            
            if latitude is None or longitude is None:
                raise ValueError("MeteoProfile._import_meteo_data: latitude and longitude must be provided if no data file is provided.")
            
            try:
                self._df_tmy, self._elevation = self.download_tmy(latitude, longitude, api_key)
            except OutOfChileError:
                raise ValueError("MeteoProfile._import_meteo_data: The location provided is not within the Chilean territory. A meteorological data file must be provided.")
            self._tmy_utc_offset = -4
            
            self._df_tmy = self._df_tmy.filter( [ 'GHI', 'DNI', 'DHI', 'Tamb' ] )
            
        else:
            
            file_format = self._get_file_format( tmy_file_path )
            
            if file_format in [ "Solar_Explorer", "SAM" ]:
                
                if file_format == "Solar_Explorer":
                    self._import_solar_explorer_file()
                    
                elif file_format == "SAM":
                    self._import_SAM_file()
                    
            else:
                
                assert file_format is None
                
                if latitude is None or longitude is None:
                    raise ValueError("MeteoProfile._import_meteo_data: Standard-format data file detected. Latitude and longitude must be provided along with standard-format data files.")
                
                utc_offset = self._tmy_utc_offset
                
                if utc_offset is None:
                    utc_offset = self.get_utc_offset(latitude = latitude, longitude = longitude)
                    self._tmy_utc_offset = utc_offset
                    warnings.warn(f"MeteoProfile: UTC offset of the data was not provided. The value {utc_offset} was inferred from the location. This can be a cause for errors. It is recommended to specify this parameter through the argument 'tmy_utc_offset'.")
                
                self._import_standard_file()
                
                self._to_minutal()
                
                self._complete_irradiance_data()
                
                if irradiance_units is not None:
                    self._df_tmy[ 'GHI' ] = convert_units( self._df_tmy[ 'GHI' ].values.astype(float).tolist(), irradiance_units, "W/m2" )
                    self._df_tmy[ 'DNI' ] = convert_units( self._df_tmy[ 'DNI' ].values.astype(float).tolist(), irradiance_units, "W/m2" )
                    self._df_tmy[ 'DHI' ] = convert_units( self._df_tmy[ 'DHI' ].values.astype(float).tolist(), irradiance_units, "W/m2" )
                    
                if temp_units is not None:
                    self._df_tmy[ 'Tamb' ] = convert_units( self._df_tmy[ 'Tamb' ].values.astype(float).tolist(), temp_units, "°C" )
        
        self._atmospheric_pressure = self.altitude_to_pressure( self._elevation )
        
        for column in self._df_tmy.columns.tolist():
            self._df_tmy[ column ] = pd.to_numeric( self._df_tmy[ column ] )
                
        self._to_minutal()
        
        self._match_january_first()
        
        assert len( self._df_tmy ) == 8760*60
        
        date_times = pd.date_range(
            
            datetime( year = 2025, month = 1, day = 1, hour = 0, minute = 0, second = 0 ),
            datetime( year = 2025, month = 12, day = 31, hour = 23, minute = 59, second = 0 ),
            freq = 'min', inclusive = 'both', tz = self._tz )
        
        self._df_tmy[ 'timestamp' ] = date_times
        
        solar_position = get_solarposition(date_times, self._latitude, self._longitude)
        
        self._df_tmy[ 'azimuth' ] = solar_position[ 'azimuth' ].values
        self._df_tmy[ 'apparent_zenith' ] = solar_position[ 'apparent_zenith' ].values
        self._df_tmy[ 'zenith' ] = solar_position[ 'zenith' ].values
        
        self._df_tmy = self._df_tmy[ [ 'timestamp', 'GHI', 'DNI', 'DHI', 'Tamb', 'azimuth', 'zenith', 'apparent_zenith' ] ]
        
    def _match_january_first( self ):
        """
        Private method that either moves meteorological
        data from the beginning to the end of the year,
        or viceversa, if the UTC offset of the data at the
        beginning of the year does not match the UTC offset
        of the time zone where the simulation is carried out.
        
        E.g. in most of the Chilean continental territory,
        the UTC offset of local time on January 1st is -3;
        however, the UTC offset of the data provided by
        `Ministry of Energy's "Solar Explorer" <https://solar.minenergia.cl/inicio>`_
        is -4. Thus, the last hour of the year is moved to become
        the first one, in order to match the expected offset of -3.
        
        Returns
        -------
        None.
        
        """
        
        df_tmy = self._df_tmy
        latitude = self._latitude
        longitude = self._longitude
        tz = self._tz
        utc_offset = self._tmy_utc_offset
        
        if tz == "auto":
            self._tz = self.get_timezone(latitude, longitude)
        elif tz is None:
            raise ValueError("MeteoProfile: Time zone cannot be None.")
        else:
            auto_tz = self.get_timezone(latitude, longitude)
            if auto_tz != self._tz:
                warnings.warn(f"MeteoProfile: Time zone provided by the user '{self._tz}' does not match the time zone found for the location: '{auto_tz}'. User-provided value will be used.")
            
        utc_offset_1st_January = self.get_utc_offset( timezone = self._tz , month = 1 ) #-3
            
        assert len( df_tmy ) == 8760*60
        
        mismatch_minutes = int( np.round( (utc_offset_1st_January - utc_offset)*60 ) ) # In Chile: -3 - (-4) = 1 -> *60 = 60
        
        if mismatch_minutes == 0:
            return
        
        columns = df_tmy.columns.tolist()
        new_df = pd.DataFrame()
        
        if mismatch_minutes > 0:
            for column in columns:
                values_list = df_tmy[ column ].values.astype( float ).tolist()
                last_section = values_list[ -mismatch_minutes: ]
                values_list = last_section + values_list
                values_list = values_list[ : 8760*60 ]
                new_df[ column ] = values_list
        
        else:
            for column in columns:
                values_list = df_tmy[ column ].values.astype( float ).tolist()
                first_section = values_list[ : mismatch_minutes ]
                values_list = values_list + first_section
                values_list = values_list[ - 8760*60: ]
                new_df[ column ] = values_list
                
        self._df_tmy = new_df
    
    def _to_minutal( self ):
        """
        Private method to convert data
        with resolution lower than minutal to minutal.
        
        This is done by interpolating the values, considering
        that each data sample corresponds to the
        instant at the middle of the corresponding time span.
        E.g. for hourly data (in which case the yearly
        data should contain 8762 data samples), the
        first data sample is assumed to correspond
        to 00:30 on January 1st; the second one to 01:30, etc.
        For data with 30-minute resolution, the
        first data sample is assumed to correspond
        to 00:15 on January 1st; the second one to 00:45, etc.
        
        Returns
        -------
        None.
        
        """
        
        df = self._df_tmy
            
        if len( df ) == 8760*60:
            return
            
        minutes_per_sample = 8760*60/len( df )
        first_sample_time = minutes_per_sample/2
        
        original_time_axis = [ first_sample_time + minutes_per_sample*i for i in range( len( df ) ) ]
        
        goal_time_axis = list( range( 8760*60 ) )
        
        new_df = pd.DataFrame()
        columns = df.columns.tolist()
        for column in columns:
            try:
                new_df[ column ] = np.interp( goal_time_axis, original_time_axis, df[ column ].values )
            except:
                raise Exception(f"MeteoProfile._to_minutal: column '{column}' could not be interpolated.")
                
        self._df_tmy = new_df
    
    @staticmethod
    def _get_file_format( file_path ):
        """
        Method to analyze whether a user-provided csv
        file matches the
        `Solar Explorer <https://solar.minenergia.cl/inicio>`__
        format or the `SAM <https://sam.nlr.gov/>`__ format.
        
        If the file is recognized as having one of those formats,
        the method returns one of the strings
        'Solar_Explorer' or 'SAM', respectively.
        
        If no format is recognized, the method returns None.
        
        Parameters
        ----------
        file_path : str or pathlib.Path
            Path of the file to be analyzed.

        Returns
        -------
        str or NoneType
            File format ('Solar_Explorer' or 'SAM').
            If no format is recognized, None is returned.

        """
        
        with open( file_path ) as file:
            first_line = file.readline().rstrip("\n")
            if first_line == "DATOS HORARIOS GENERADOS CON EL EXPLORADOR DE ENERGIA SOLAR PARA UN ANIO METEOROLOGICO TIPICO":
                return "Solar_Explorer"
            if first_line == "Source,Location ID,City,State,Country,Latitude,Longitude,Time Zone,Elevation":
                return "SAM"
            return None
        
    @staticmethod
    def _validate_argument( argument_name, value ):
        """
        Private method to confirm that a certain argument
        provided by the user matches the expected
        type and other restrictions such as range,
        in the case of numeric values.
        
        In some cases, this method modifies the
        format of the argument, e.g. it
        turns numpy 1D arrays to lists.
        
        Parameters
        ----------
        argument_name : str
            Name to identify the argument.
        value : any
            Argument value.

        Raises
        ------
        ValueError
            Any discrepancy between the
            expected value and the value provided.

        Returns
        -------
        value : any
            Processed value. In most cases,
            the value returned is the same as the input.
        
        """
        if type(argument_name) is not str:
            raise TypeError("MeteoProfile._validate_argument: Argument 'argument_name' must be a string.")
            
        if value is None:
            return value
        
        if argument_name in [ "latitude", "longitude" ]:
            try:
                value = float( value )
            except:
                raise ValueError( f"MeteoProfile: Argument '{argument_name}' must be convertible to type float." )
                
        if argument_name == "ground_albedo":
            try:
                value = float( value )
            except:
                raise ValueError( f"MeteoProfile: Argument '{argument_name}' must be convertible to type float." )
                
            if not value >= 0 and value < 1:
                raise ValueError( "MeteoProfile: Argument 'ground_albedo' must be >= 0 and < 1." )
            
                
        if argument_name == "api_key":
            try:
                value = str( value )
            except: 
                ValueError( "MeteoProfile: Argument 'api_key' must be convertible type 'str'." )
                
        if argument_name == "tmy_file_path":
            try:
                value = Path( value )
            except:
                raise ValueError( "MeteoProfile: Argument 'tmy_file_path' must be convertible to type pathlib.Path." )
                
        if argument_name in [
                
                "ghi_col_name",
                "dni_col_name",
                "dhi_col_name",
                "Tamb_col_name",
                
                ]:
            
            try:
                value = str( value )
            except: 
                raise ValueError( f"MeteoProfile: Argument '{argument_name}' must be convertible type 'str'." )
                
        if argument_name == "tmy_utc_offset":
            
            try:
                value = float( value )
            except:
                raise ValueError( "MeteoProfile: Argument 'tmy_utc_offset' must be convertible type 'float'." )
                
        if argument_name in [
                
                "sep",
                "delimiter",
                
                ]:
            
            try:
                value = str( value )
            except: 
                raise ValueError( f"MeteoProfile: Argument '{argument_name}' must be convertible type 'str'." )
                
        if argument_name in [
                
                "irradiance_units",
                "temp_units",
                "T_units",
                "elevation_units",
                
                ]:
            
            try:
                value = str( value )
            except: 
                raise ValueError( f"MeteoProfile: Argument '{argument_name}' must be convertible type 'str'." )
                
        if argument_name == "elevation":
            
            try:
                value = float( value )
            except:
                raise ValueError( "MeteoProfile: Argument 'elevation' must be convertible type 'float'." )
                
        if argument_name in [
                
                "tz",
                "time_zone",
                
                ]:
            
            try:
                value_2 = float( value )
                value_2 = MeteoProfile.utc_offset_num_to_str( value_2 )
                value = value_2
            except:
                try:
                    value = str( value )
                except:
                    raise ValueError( f"MeteoProfile: Argument '{argument_name}' must be either str (time zone name) or int/float (utc offset)." )
                    
        if argument_name == "solar_field":
            
            from .solar import SolarField
            
            if not isinstance( value, SolarField ):
                raise ValueError( "MeteoProfile: Argument 'solar_field' must be an instance of sercpy.solar.SolarField." )
        
        return value
    
    @staticmethod
    def is_Chile( latitude, longitude ):
        """
        Determine whether a certain
        location lies within the Chilean territory.
        
        This static method works for
        continental as well as insular Chilean territories.
        
        In Antarctica, this method does not
        return `True` for the whole territory claimed by
        Chile; however, it does return `True` for places
        close to the important Chilean settlements in Antarctica.
        
        Parameters
        ----------
        latitude : float
            Latitude of the location (degree).
        longitude : float
            Longitude of the location (degree).
        
        Raises
        ------
        ValueError
            If the latitude or longitude introduced
            cannot be interpreted as floating point values.
        
        TimeZoneError
            If the time zone cannot be determined
            for the location introduced.
        
        Returns
        -------
        result : bool
            Boolean value defining whether the location lies within the Chilean territory.
        
        """
        
        try:
            latitude = float( latitude )
            longitude = float( longitude )
        except:
            raise ValueError( "MeteoProfile.is_Chile: latitude and longitude must be convertible to float." )
        
        try:
            timezone = timezone_at(lng = longitude, lat = latitude)
        except:
            raise TimeZoneError( "MeteoProfile.is_Chile: Time zone not found by 'timezonefinder.timezone_at' function." )
    
        return timezone in [ "America/Santiago", "Pacific/Easter", "America/Coyhaique", "America/Punta_Arenas" ]
    
    @staticmethod
    def get_timezone( latitude, longitude ):
        """
        Determine the time zone to which a location corresponds.
        
        Static method.
        
        Parameters
        ----------
        latitude : float
            Latitude of the location (degree).
        longitude : float
            Longitude of the location (degree).
        
        Raises
        ------
        ValueError
            If the latitude or longitude introduced
            cannot be interpreted as floating point values.
        TimeZoneError
            If the time zone cannot be
            determined for the location introduced.
        
        Returns
        -------
        time_zone : str
            Name of the time zone.
        
        """
        try:
            latitude = float( latitude )
            longitude = float( longitude )
        except:
            raise ValueError( "MeteoProfile.get_timezone: latitude and longitude must be convertible to float." )
            
        try:
            timezone = timezone_at(lng = longitude, lat = latitude)
        except:
            raise TimeZoneError( "MeteoProfile.get_timezone: Time zone could not be determined." )
        
        return timezone
    
    @staticmethod
    def download_tmy(
            latitude,
            longitude,
            api_key = None):
        """
        Download a TMY profile within the Chilean territory.
        
        This static method can be used to call
        `"API Energias Renovables" <https://api.minenergia.cl/>`_
        from the `Ministry of Energy of Chile <https://www.energia.gob.cl/>`_
        to obtain TMY (typical meteorological year) data.
        
        It downloads the data generated by that site and returns a
        pandas.DataFrame object with the the
        components: GHI, DNI, DHI, and ambient temperature.
        
        The location provided must be
        within the Chilean territory.
        
        Parameters
        ----------
        latitude : float
            Latitude of the location (degree).
        longitude : float
            Longitude of the location (degree).
        api_key : str, optional
            API key for the 'API Energias Renovables' website.
            If no value is provided to this function,
            it is expected that this key was previously
            saved by the user with the function
            `sercpy.config.set_api_key`.
    
        Raises
        ------
        
        TypeError
            If the arguments do not match the expected types
        
        TMYError
            Errors such as connection error, timeout error, incorrect API key, etc.
            
        OutOfChileError
            If the location provided is not within the Chilean territory
            
        Returns
        -------
        df : pandas.DataFrame
            DataFrame containing the the data of a typical meteorological
            year (TMY) with the components: GHI, DNI, DHI,
            and ambient temperature. It has 8760 rows, one
            for each hour of a year. Irradiances are
            expressed in W/m2. Temperature is expressed in °C.
        elevation : float
            Elevation of the specified location (in meters).
    
        """
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except:
            raise TypeError("MeteoProfile.download_tmy Parameters 'latitude' and 'longitude' must be convertible to type 'float'.")
        
        if api_key is None:
            api_key = get_api_key()
            if api_key is None:
                raise TMYError("MeteoProfile.download_tmy: No API key available. This key must either be provided as a parameter to the function (argument 'api_key') or be saved with the function config.set_api_key.")
            
        if type( api_key ) is not str:
            raise TypeError( "MeteoProfile.download_tmy: api_key must be a string." )
            
        if api_key == "":
            raise TMYError("MeteoProfile.download_tmy: Empty API key.")
            
        if not MeteoProfile.is_Chile( latitude, longitude ):
            raise OutOfChileError("MeteoProfile.download_tmy: Location provided is not located within the Chilean territory.")
        
        # API's url
        url = "https://api.exploradorenergia.cl/api/proxy"
        
        # Request header
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Token {api_key}"
        }
        
        # Request body data
        payload = {
            "action": {
                "action": "series",
                "interval": "hour",
                "stat": "mean",
                "tmy": True
            },
            "period": {
                "start": "1980-01-01",
                "end": "2017-12-31"
            },
            "export": {
                "label": "datos",
                "format": "csv"
            },
            "variables": [
                {
                    "id": "ghi",
                    "options": {
                        "label": "GHI",
                        "stat": "default",
                        "band": "full",
                        "clearsky": False,
                        "fill_missing": True
                    }
                },
                {
                    "id": "dni",
                    "options": {
                        "label": "DNI",
                        "stat": "default",
                        "band": "full",
                        "clearsky": False,
                        "fill_missing": True
                    }
                },
                {
                    "id": "dif",
                    "options": {
                        "label": "DHI",
                        "stat": "default",
                        "band": "full",
                        "clearsky": False,
                        "fill_missing": True,
                        "receptor": {
                            "type": "hori",
                            "azimuth": 0,
                            "elev1": 0,
                            "elev2": 0,
                            "hsatmax": 45,
                            "optimize": False,
                            "optimize_on_rglb": False
                        }
                    }
                },
                {
                    "id": "tempc",
                    "options": {
                        "label": "Tamb",
                        "stat": "default",
                        "recon": "on"
                    }
                }
            ],
            "position": [
                {
                    "label": "S1",
                    "type": "point",
                    "lon": longitude,
                    "lat": latitude,
                }
            ]
        }
        
        try:
            # Carry out POST request
            response = requests.post(url, headers=headers, json=payload, timeout = (10, 40))
            
            # Verify response status code
            if response.status_code == 200:
                # Convert response to python dictionary
                response_data = json.loads(response.text)
                
                csv_url = response_data.get('url')
                
                if not csv_url:
                    raise TMYError("MeteoProfile.download_tmy: No url was received from 'API Energias Renovables' (url: https://api.minenergia.cl/). Probably, the location provided is outside the accepted range.")
                    
                # Download CSV content
                csv_response = requests.get(csv_url)
                if csv_response.status_code == 200:
                    # Process CSV content
                    
                    file_content = csv_response.text
                    lines = file_content.split('\n')
                    variable_list = ['Date'] + [ payload['variables'][i]['options']['label'] for i in range(len(payload['variables'])) ]
                    data = { variable_list[i]: [] for i in range(len(variable_list)) } 
                    data_start = False
                    extract_elevation = False
                    for line in lines:
                        if extract_elevation:
                            line_list = line.split(',')
                            elevation = float(line_list[-1])
                            extract_elevation = False
                        if line.startswith('Nombre,Longitud,Latitud,Altura Terreno (m)'):
                            extract_elevation = True
                        if line.startswith('FECHA'):
                            data_start = True
                        elif data_start and line.strip():
                            line_list = line.split(',')
                            assert len(line_list) == len(variable_list)
                            for i in range(len(variable_list)):
                                if i == 0:
                                    data[variable_list[i]].append(line_list[i])
                                else:
                                    data[variable_list[i]].append(float(line_list[i]))
                    
                    df = pd.DataFrame.from_dict(data)
                    
                    return df, elevation
                
        # Manage errors
                
                else:
                    raise TMYError("MeteoProfile.download_tmy: The data could not be downloaded from the url provided by 'API Energias Renovables' (url: https://api.minenergia.cl/). Check your internet connection and try again later.")
                    
            else:
                if response.status_code == 403:
                    raise TMYError("MeteoProfile.download_tmy: The data could not be downloaded from 'API Energias Renovables' (url: https://api.minenergia.cl/). Response status code: 403 (non-valid API Key)")
                else:
                    raise TMYError(f"MeteoProfile.download_tmy: The data could not be downloaded from 'API Energias Renovables' (url: https://api.minenergia.cl/). Response status code: {response.status_code}")
            
        except requests.exceptions.ConnectionError:
            raise TMYError("MeteoProfile.download_tmy: Could not connect to the server. Check your internet connection and try again later.")
            
        except requests.exceptions.Timeout:
            raise TMYError("MeteoProfile.download_tmy: The server took too long to respond.")
            
        except requests.exceptions.RequestException as e:
            raise TMYError("MeteoProfile.download_tmy: A requests/network error occurred:", e)
    
    @staticmethod
    def altitude_to_pressure(
            
            altitude,
            altitude_units = None,
            pressure_units = None ):
        """
        Compute the atmoshperic pressure from the altitude.
        
        Static method.

        Parameters
        ----------
        altitude : float
            Altitude where the pressure needs to
            be computed. Available range
            in meters: -500 to 10,000.
        
        altitude_units : str, optional
            Units with which the altitude is
            being provided. If not provided,
            it defaults to `"m"`. See :doc:`/units/units`.
        
        pressure_units : str, optional
            Units with which the pressure is meant to
            be returned. If not provided,
            it defaults to `"Pa"`. See :doc:`/units/units`.

        Returns
        -------
        pressure : float
            Pressure computed at the altitude introduced.

        """
        
        try:
            altitude = float( altitude )
        except:
            raise ValueError( "MeteoProfile.altitude_to_pressure: altitude must be convertible to type 'float'." )
        
        if altitude_units is not None:
            altitude = convert_units(altitude, altitude_units, 'm')
            
        if not ( altitude >= -500 and altitude <= 10000 ):
            raise ValueError( f"MeteoProfile.altitude_to_pressure: altitude must lie within the range: -500 m <= altitude <= 10,000 m. Altitude introduced: {altitude} m." )
        
        Pb = 101325 # Reference pressure, Pa
        Tref = 273.15 + 15 # Reference temperature, K
        R = 8.31432 # Gas constant, J/mol K
        M = 0.0289644 # Air molar mas, kg/mol
        g = 9.80665 # Gravity acceleration, m/s2
        temp_gradient = -6.5e-3 # Temperature gradient, K/m
        
        base = Tref/( Tref + temp_gradient*altitude )
        exponent = g*M/( R * temp_gradient )
        
        pressure = Pb*base**exponent
        
        if pressure_units is not None:
            pressure = convert_units( pressure, 'Pa', pressure_units )
        
        return pressure
    
    def _compute_T_mains_Profile( self ):
        """
        Private method to compute the
        mains water temperature throughout the year.
        
        The function uses the
        `algorithm proposed by Burch and Christensen <https://www.osti.gov/biblio/981988>`_,
        which considers the yearly ambient temperature profile.
        
        Returns
        -------
        None
        
        """
        
        month_start_idx_list = [ 0 ]
        for month in range(2, 13):
            month_start_idx = self._instant_to_index( month, 1, 0, 0 )
            if len( month_start_idx ) == 0:
                month_start_idx = self._instant_to_index( month, 1, 1, 0 )
                assert len( month_start_idx ) > 0
            month_start_idx_list.append( month_start_idx[ 0 ] )
        month_start_idx_list.append( len( self._df_tmy ) )
        
        assert len( month_start_idx_list ) == 13
        
        Monthly_Mean_T_amb_List = [  np.mean( self._df_tmy[ "Tamb" ].values[ month_start_idx_list[ month_index ] : month_start_idx_list[ month_index + 1 ] ] )  for month_index in range(12) ]
        
        T_amb_ann =  np.mean( self._df_tmy[ "Tamb" ].values ) 
        delta_T_amb = ( max(Monthly_Mean_T_amb_List) - min(Monthly_Mean_T_amb_List) )/2
        delta_T_offset = 3.3333333
        T_ref = 6.6666667
        K1 = 0.4
        K2 = 0.018
        K3 = float( 35*np.pi/180 )
        K4 = -3.1416e-4
        delta_T_mains = (K1 + K2*(T_amb_ann - T_ref))*delta_T_amb
        phi_lag = K3 + K4*(T_amb_ann - T_ref)
        phi_amb = float( (104.8 + 180)*np.pi/180 )
        # phi_lat: Correct phase if the latitude corresponds to the northern hemisphere
        if self._latitude >= 0:
            phi_lat = float( np.pi )
        else:
            phi_lat = 0
        T_mains_avg = T_amb_ann + delta_T_offset
        
        t_array = np.linspace( 0, 8760 - 1/60, 8760*60 )
        
        self._df_tmy[ "Tmains" ] = T_mains_avg + delta_T_mains*np.sin( (2*np.pi/8760)*t_array - phi_lag - phi_amb + phi_lat )
    
    def compute_poa_irradiance( self, solar_field ):
        """
        Compute the conditions
        relative to a specific solar field.
        
        When this method is called, the following data is
        added to the yearly meteorological profiles stored by the
        `MeteoProfile` instance:
            
            - Plane-of-array irradiance
            - Incidence angle modifier (IAM) factors
        
        Something worth remarking is that both results mentioned above
        are computed and stored separately for the non-shadeable collectors
        (i.e. the collectors of the first row, which are not subject to self-shading)
        and for the shadeable collectors as well.
        
        Hence, the following columns are added to the yearly meteorological dataset:
            
            - `"irradiance_first_row"`
            - `"irradiance_shadeable_rows"`
            - `"IAM_first_row"`
            - `"IAM_shadeable_rows"`
            
        In both irradiance columns the data is expressed in W/m2.
        The data in the IAM columns is non-dimensional.
        
        This is not a static method and
        should be called for an already-defined MeteoProfile instance.
        
        The results obtained by this method
        can then be retrieved with `MeteoProfile.get_conditions`.
        
        Parameters
        ----------
        solar_field : :doc:`SolarField </devices/solar/solar_field_class>`
            Solar field for which the aforementioned results are computed.
        
        Returns
        -------
        None
        
        """
        
        if solar_field is None:
            raise TypeError("MeteoProfile.compute_poa_irradiance: Argument 'solar_field' cannot be None.")
        
        self._solar_field = self._validate_argument("solar_field", solar_field)
        
        coll_tilt_auto = abs( self._latitude )
        if self._latitude > 0:
            coll_azimuth_auto = 180
        else:
            coll_azimuth_auto = 0
        
        self._solar_field.set_auto_attributes( coll_tilt = coll_tilt_auto, coll_azimuth = coll_azimuth_auto, ground_albedo = self._ground_albedo )
        
        date_times = pd.DatetimeIndex( self._df_tmy[ 'timestamp' ] )
        
        doy = [ dt.day_of_year for dt in date_times ]
        
        irradiance_first_row, IAM_first_row, irradiance_shadeable_rows, IAM_shadeable_rows = self.solar_field.compute_poa_irradiance(
            
            GHI = self._df_tmy[ 'GHI' ].values,
            DNI = self._df_tmy[ 'DNI' ].values,
            DHI = self._df_tmy[ 'DHI' ].values,
            apparent_solar_zenith = self._df_tmy[ 'apparent_zenith' ].values,
            solar_azimuth = self._df_tmy[ 'azimuth' ].values,
            doy = doy, )
        
        self._df_tmy[ 'irradiance_first_row' ] = irradiance_first_row
        self._df_tmy[ 'irradiance_shadeable_rows' ] = irradiance_shadeable_rows
        self._df_tmy[ 'IAM_first_row' ] = IAM_first_row
        self._df_tmy[ 'IAM_shadeable_rows' ] = IAM_shadeable_rows
        
    def _process_datetime( self, datetime, argument_name ):
        
        try:
            month = datetime.month
        except AttributeError:
            try:
                month = datetime[ 'month' ]
            except:
                raise TypeError(f"MeteoProfile.get_conditions: {argument_name} is expected to have an attribute called 'month'.")
        
        try:
            day = datetime.day
        except AttributeError:
            try:
                day = datetime[ 'day' ]
            except:
                raise TypeError(f"MeteoProfile.get_conditions: {argument_name} is expected to have an attribute called 'day'.")
        
        try:
            hour = datetime.hour
        except AttributeError:
            try:
                hour = datetime[ 'hour' ]
            except:
                raise TypeError(f"MeteoProfile.get_conditions: {argument_name} is expected to have an attribute called 'hour'.")
        
        try:
            minute = datetime.minute
        except AttributeError:
            try:
                minute = datetime[ 'minute' ]
            except:
                raise TypeError(f"MeteoProfile.get_conditions: {argument_name} is expected to have an attribute called 'minute'.")
        
        try:
            assert month.is_integer()
        except:
            raise TypeError(f"MeteoProfile.get_conditions: Attribute 'month' of the { argument_name.lower() } must be an integer value.")
        
        try:
            assert day.is_integer()
        except:
            raise TypeError(f"MeteoProfile.get_conditions: Attribute 'month' of the { argument_name.lower() } must be an integer value.")
        
        try:
            assert hour.is_integer()
        except:
            raise TypeError(f"MeteoProfile.get_conditions: Attribute 'hour' of the { argument_name.lower() } must be an integer value.")
        
        try:
            assert minute.is_integer()
        except:
            raise TypeError(f"MeteoProfile.get_conditions: Attribute 'minute' of the { argument_name.lower() } must be an integer value.")
        
        month = int( month )
        day = int( day )
        hour = int( hour )
        minute = int( minute )
        
        if month == 2 and day == 29:
            warnings.warn("MeteoProfile.get_conditions: Data for February 29 was requested. Leap years are not supported. Data for February 28 is returned instead.")
            day = 28
        
        if not ( month >= 1 and month <= 12 ):
            raise ValueError(f"MeteoProfile.get_conditions: Attribute 'month' of the { argument_name.lower() } is out of the expected range: 1 <= month <= 12.")
        
        if day < 1:
            raise ValueError(f"MeteoProfile.get_conditions: Attribute 'day' of the { argument_name.lower() } must be >= 1.")
        if day > 28:
            max_day_allowed = [ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31  ][ month - 1 ]
            if day > max_day_allowed:
                raise ValueError(f"MeteoProfile.get_conditions: Attribute 'day' of the { argument_name.lower() } (value: {day}) is larger than the number of days of the month specified ({max_day_allowed}).")
        
        if not ( hour >= 0 and hour <= 23 ):
            raise ValueError(f"MeteoProfile.get_conditions: Attribute 'hour' of the { argument_name.lower() } is out of the expected range: 0 <= hour <= 23.")
        
        if not ( minute >= 0 and minute <= 59 ):
            raise ValueError(f"MeteoProfile.get_conditions: Attribute 'minute' of the { argument_name.lower() } is out of the expected range: 0 <= minute <= 59.")
        
        return month, day, hour, minute
        
    def _instant_to_index( self, month, day, hour, minute ):
        """
        Private method to determine the index
        of a certain index within the
        main DataFrame of the MeteoProfile instance.

        Parameters
        ----------
        month : int
            Month number (1 to 12).
        
        day : int
            Day number (1 to the number of days of the corresponding month).
        
        hour : int
            Hour (0 to 23).
        
        minute : int
            Minute (0 to 59).

        Raises
        ------
        ValueError
            If any of the inputs is not within the accepted range.

        Returns
        -------
        idx : list
            List of indices of the DataFrame that coincide
            with the instant defined by the inputs.
            This list almost always has a length equal
            to one. It could also have a length equal
            to zero or equal to two, because of
            time changes due to daylight saving time.

        """
        
        mask = (
            
            ( self._df_tmy[ "timestamp" ].dt.month == month ) &
            ( self._df_tmy[ "timestamp" ].dt.day == day     ) &
            ( self._df_tmy[ "timestamp" ].dt.hour == hour   ) &
            ( self._df_tmy[ "timestamp" ].dt.minute == minute )
            
            )
        
        idx = self._df_tmy.index[ mask ].tolist()
        
        return idx
    
    def get_conditions(
            self,
            *args,
            include_right = True,
            irradiance_units = None,
            temp_units = None,
            T_units = None,
            angle_units = None ):
        
        """
        Get the meteorological conditions for
        a certain instant or time period.
        
        Calling this method without positional arguments
        (see ***args** in the **Parameters** section below), yields the
        whole dataset stored by the `MeteoProfile` instance.
        This dataset consists of a
        `pandas.DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_,
        with minutal resolution, where the data
        starts on January 1st at 00:00, and
        ends on December 31st at 23:59.
        
        The columns of the `DataFrame` are:
            
            - `"timestamp"`: Column of `pandas.Timestamp <https://pandas.pydata.org/docs/reference/api/pandas.Timestamp.html>`_
              instances defining the moment each sample corresponds to.
            - `"GHI"`: Global horizontal irradiance.
            - `"DNI"`: Direct normal irradiance.
            - `"DHI"`: Diffuse horizontal irradiance.
            - `"azimuth"`: Azimuthal angle of the solar position
              (degrees east of north). See the
              :doc:`documentation on azimuthal angles </devices/solar/azimuthal_angle>`
              for more information on the format of this value.
            - `"zenith"`: Zenithal angle of the solar position.
            - `"apparent_zenith"`: Apparent zenithal angle of the solar position.
              See `get_solarposition by pvlib <https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.solarposition.get_solarposition.html>`_.
            - `"Tamb"`: Ambient temperature.
            - `"Tmains"`: Mains water temperature, computed with the algorithm
              described in the `paper by Burch and Christensen <https://www.osti.gov/biblio/981988>`_.
            
        Only if a :doc:`SolarField </devices/solar/solar_field_class>`
        instance has been used to compute the profiles relative
        to that solar field, either by providing
        the solar field when initializing the
        :doc:`MeteoProfile </operating_conditions/meteo_profile>`
        instance, or by calling the method
        :doc:`MeteoProfile.compute_poa_irradiance
        </operating_conditions/meteo_profile_methods/compute_poa_irradiance>`
        after initialization, the following columns
        are also included in the `DataFrame`:
            
            - `"aoi"`: Angle of incidence on the solar field array (degrees, °). The value
              is `np.nan` for values outside of the sky dome visible from
              the plane of the array (i.e., values larger than 90°).
            - `"aoi_l"`: Longitudinal angle of incidence on the solar field array (degrees, °).
              The value is `np.nan` for values outside of the sky dome
              visible from the plane of the array (i.e., values larger than 90°).
              See :doc:`SolarField.compute_incidence_angles
              </devices/solar/solarfield_methods/compute_incidence_angles>`
              for more details.
            - `"aoi_t"`: Transversal angle of incidence on the solar field array (degrees, °).
              The value is `np.nan` for values outside of the sky dome
              visible from the plane of the array (i.e., values larger than 90°).
              See :doc:`SolarField.compute_incidence_angles
              </devices/solar/solarfield_methods/compute_incidence_angles>`
              for more details.
            - `"irradiance_first_row"`: Irradiance inciding on the
              first row of collectors/panels (not subject to self-shading).
            - `"irradiance_shadeable_rows"`: Irradiance inciding on the
              collector rows that are subject to self-shading.
            - `"IAM_first_row"`: Incidence angle modifier
              factor for the first collector row (not subject to self-shading).
            - `"IAM_shadeable_rows"`: Incidence angle modifier
              factor for the collector rows that are subject to self-shading.
        
        If the data for a single instant is needed, it can be retrieved
        by specifying a single
        `datetime.datetime <https://docs.python.org/3/library/datetime.html#datetime.datetime>`_
        instance as positional argument. In this case, a
        `dictionary <https://docs.python.org/3/tutorial/datastructures.html#dictionaries>`_
        with the same keys as the column names of the `DataFrame` just discussed is returned
        (without `timestamp`).
        
        If the data for a certain time period of the year is needed, this period
        can be specified by providing two
        `datetime.datetime <https://docs.python.org/3/library/datetime.html#datetime.datetime>`_
        instances as positional arguments. These two arguments are interpreted
        as the initial instant and the final instant of the time period needed
        (see also the parameter `include_right` for this case).
        
        Parameters
        ----------
        *args : `datetime.datetime <https://docs.python.org/3/library/datetime.html#datetime.datetime>`_, optional
            Either one, two, or no `datetime.datetime` instances can be provided
            as positional arguments. In the first case, the data for a single instant
            is returned. In the second case, a time period is returned.
            In the third case, the dataset encompassing a whole year is returned.
        
        include_right : bool, optional
            Whether to include the instant given by the second `datetime.datetime`
            instance provided as positional argument within the `DataFrame`
            returned. If set to `False`, the minute just before the second
            `datetime.datetime` instance provided will be the last minute
            included in the `DataFrame`. If not provided,
            it defaults to `True`.
        
        irradiance_units : str, optional
            Units in which the irradiance values should be returned.
            If not specified, it defaults to `"W/m2"`.
            See :doc:`Units </units/units>`.
        
        temp_units : str, optional
            Units in which the temperature values should be returned.
            If not specified, it defaults to `"°C"`.
            See :doc:`Units </units/units>`.
        
        T_units : str, optional
            Alias for `temp_units`.
        
        angle_units : str, optional
            Units in which the angle values should be returned.
            If not specified, it defaults to `"°"` (degrees).
            See :doc:`Units </units/units>`.
        
        Returns
        -------
        conditions : `dict <https://docs.python.org/3/tutorial/datastructures.html#dictionaries>`_ or `pandas.DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_
            A `dictionary <https://docs.python.org/3/tutorial/datastructures.html#dictionaries>`_
            is returned when the conditions for a single instant in time are asked for.
            A `DataFrame <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_
            is returned for longer time periods.
            
        """
        
        if not len( args ) in [ 0, 1, 2 ]:
            raise ValueError("MeteoProfile.get_conditions: Number of positional arguments must be either 0, 1, or 2.")
        
        result = self._df_tmy.copy()
        
        if len( args ) == 2:
            
            month_1, day_1, hour_1, minute_1 = self._process_datetime( args[ 0 ], "First positional argument" )
            month_2, day_2, hour_2, minute_2 = self._process_datetime( args[ 1 ], "Second positional argument" )
            
            index_1 = self._instant_to_index( month_1, day_1, hour_1, minute_1 )
            index_2 = self._instant_to_index( month_2, day_2, hour_2, minute_2 )
            
            if len( index_1 ) == 0:
                raise ValueError("MeteoProfile.get_conditions: Initial instant introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
            if len( index_2 ) == 0:
                raise ValueError("MeteoProfile.get_conditions: Final instant introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
            
            index_1 = index_1[ 0 ]
            index_2 = index_2[ 0 ]
            
            index_1 = index_1[ 0 ]
            index_2 = index_2[ 0 ]
            
            if include_right:
                index_2 = index_2 + 1
            
            if not index_2 > index_1:
                raise ValueError("MeteoProfile.get_conditions: Instants provided as positional arguments are not ordered in time.")
            
            result = result[ index_1 : index_2 ]
        
        elif len( args ) == 1:
            
            month, day, hour, minute = self._process_datetime( args[ 0 ], "Positional argument" )
            
            index = self._instant_to_index( month, day, hour, minute )
            
            if len( index ) == 0:
                raise ValueError("MeteoProfile.get_conditions: Instant introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
                
            index = index[0]
            
            result_dict = {}
            
            for column in result.columns.tolist():
                
                if column == "timestamp":
                    continue
                
                result_dict[ column ] = float( result[ column ].values[ index ] )
                
            result = result_dict
            
        assert type( result ) in [ dict, pd.DataFrame ]
        
        if type( result ) is dict:
            result_keys = list( result.keys() )
        else:
            result = result.reset_index( drop = True )
            result_keys = result.columns.tolist()
        
        if irradiance_units is not None:
            
            try:
                assert get_unit_types( irradiance_units ) == 'power / area'
            except:
                raise ValueError("MeteoProfile.get_conditions: Argument 'irradiance_units' was not recognized as valid units for irradiance.")
            
            for key in self.irradiance_columns:
                if key in result_keys:
                    try:
                        result[ key ] = convert_units( result[ key ].values, 'W/m2', irradiance_units )
                    except AttributeError:
                        result[ key ] = convert_units( result[ key ], 'W/m2', irradiance_units )
        
        if temp_units is not None or T_units is not None:
            
            if temp_units is not None and T_units is not None:
                raise TypeError("MeteoProfile.get_conditions: Arguments 'temp_units' and 'T_units' cannot be both provided at the same time.")
                
            if T_units is not None:
                temp_units = T_units
            
            try:
                assert get_unit_types( temp_units ) == 'temperature'
            except:
                raise ValueError("MeteoProfile.get_conditionss: Temperature units provided were not recognized as valid units for temperature.")
            
            for key in self.temp_columns:
                if key in result_keys:
                    try:
                        result[ key ] = convert_units( result[ key ].values, '°C', temp_units )
                    except AttributeError:
                        result[ key ] = convert_units( result[ key ], '°C', temp_units )
                        
        if angle_units is not None:
            
            try:
                assert get_unit_types( angle_units ) == 'angle'
            except:
                raise ValueError("MeteoProfile.get_conditions: Argument 'angle_units' was not recognized as valid angle units.")
            
            for key in self.angle_columns:
                if key in result_keys:
                    try:
                        result[ key ] = convert_units( result[ key ].values.tolist(), 'deg', angle_units )
                    except AttributeError:
                        result[ key ] = convert_units( result[ key ], 'deg', angle_units )
        
        return result
    
        # if not len( args ) in [ 0, 1, 2 ]:
        #     raise ValueError("MeteoProfile.get_conditions: Number of positional arguments must be either 0, 1, or 2.")
            
        # result = self._df_tmy.copy()
        
        # if len( args ) == 2:
            
        #     try:
                
        #         dt1 = args[0]
        #         dt2 = args[1]
                
                
        #         month_1 = int( dt1.month )
        #         day_1 = int( dt1.day )
        #         hour_1 = int( dt1.hour )
        #         minute_1 = int( dt1.minute )
                
        #         month_2 = int( dt2.month )
        #         day_2 = int( dt2.day )
        #         hour_2 = int( dt2.hour )
        #         minute_2 = int( dt2.minute )
                
        #     except:
                
        #         raise ValueError("MeteoProfile.get_conditions: Both positional arguments must have attributes named 'year', 'month', 'day', 'hour' and 'minute', convertible to type 'int'.")
            
        #     if month_2 == 1 and day_2 == 1 and hour_2 == 0 and minute_2 == 0 and not include_right:
        #         month_2 = 12
        #         day_2 = 31
        #         hour_2 = 23
        #         minute_2 = 59
        #         include_right = True
            
        #     index_1 = self._instant_to_index( month_1, day_1, hour_1, minute_1 )
        #     index_2 = self._instant_to_index( month_2, day_2, hour_2, minute_2 )
            
        #     if len( index_1 ) == 0:
        #         raise ValueError("MeteoProfile.get_conditions: Initial instant introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
        #     if len( index_2 ) == 0:
        #         raise ValueError("MeteoProfile.get_conditions: Final instant introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
            
        #     index_1 = index_1[ 0 ]
        #     index_2 = index_2[ 0 ]
            
        #     if include_right:
        #         index_2 = index_2 + 1
            
        #     if not index_2 > index_1:
        #         raise ValueError("MeteoProfile.get_conditions: Instants provided as positional arguments are not ordered in time.")
            
        #     result = result[ index_1 : index_2 ]
        
        # elif len( args ) == 1:
            
        #     try:
                
        #         dt = args[ 0 ]
                
        #         month = int( dt.month )
        #         day = int( dt.day )
        #         hour = int( dt.hour )
        #         minute = int( dt.minute )
                
        #     except:
                
        #         raise ValueError("MeteoProfile.get_conditions: Positional argument must have attributes named 'month', 'day', 'hour' and 'minute', convertible to type 'int'.")
                
        #     index = self._instant_to_index( month, day, hour, minute )
            
        #     if len( index ) == 0:
        #         raise ValueError("MeteoProfile.get_conditions: Instant introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
                
        #     index = index[0]
            
        #     result_dict = {}
            
        #     for column in result.columns.tolist():
                
        #         if column == "timestamp":
        #             continue
                
        #         result_dict[ column ] = float( result[ column ].values[ index ] )
                
        #     result = result_dict
            
        # else:
            
        #     try:
                
        #         if month is not None:
        #             month = int( month )
        #         if day is not None:
        #             day = int( day )
        #         if hour is not None:
        #             hour = int( hour )
        #         if minute is not None:
        #             minute = int( minute )
                    
        #     except:
        #         raise ValueError("MeteoProfile.get_conditions: Arguments 'month', 'day', 'hour', and 'minute' must be either None or convertible to type 'int'.")
                
        #     if month is not None:
                
        #         result = result[ result[ "timestamp" ].dt.month == month ]
                
        #         if day is not None:
                    
        #             result = result[ result[ "timestamp" ].dt.day == day ]
                    
        #             if hour is not None:
                        
        #                 result = result[ result[ "timestamp" ].dt.hour == hour ]
                        
        #                 if len( result ) > 60:
        #                     result = result.head( 60 )
                        
        #                 if minute is not None:
        #                     result = result[ result[ "timestamp" ].dt.minute == minute ]
                            
        #                 if len( result ) == 0:
        #                     raise ValueError("MeteoProfile.get_conditions: Time span introduced was not found in the yearly DataFrame. This could be due to a transition to daylight saving time.")
        
        # assert type( result ) in [ dict, pd.DataFrame ]
            
        # if type( result ) is pd.DataFrame:
            
        #     result = result.reset_index( drop = True )
            
        #     result_columns = result.columns.tolist()
            
        #     if irradiance_units is not None:
        #         for column_name in self.irradiance_columns:
        #             if column_name in result_columns:
        #                 result[ column_name ] = convert_units( result[ column_name ].values.tolist(), 'W/m2', irradiance_units )
            
        #     if temp_units is not None or T_units is not None:
        #         if temp_units is None and T_units is not None:
        #             temp_units = T_units
        #         for column_name in self.temp_columns:
        #             if column_name in result_columns:
        #                 result[ column_name ] = convert_units( result[ column_name ].values.tolist(), '°C', temp_units )
            
        #     if angle_units is not None:
        #         for column_name in self.angle_columns:
        #             if column_name in result_columns:
        #                 result[ column_name ] = convert_units( result[ column_name ].values.tolist(), 'deg', angle_units )
                        
        # else:
            
        #     result_keys = list( result.keys() )
            
        #     if irradiance_units is not None:
        #         for column_name in self.irradiance_columns:
        #             if column_name in result_keys:
        #                 result[ column_name ] = convert_units( result[ column_name ], 'W/m2', irradiance_units )
            
        #     if temp_units is not None or T_units is not None:
        #         if temp_units is None and T_units is not None:
        #             temp_units = T_units
        #         for column_name in self.temp_columns:
        #             if column_name in result_keys:
        #                 result[ column_name ] = convert_units( result[ column_name ], '°C', temp_units )
            
        #     if angle_units is not None:
        #         for column_name in self.angle_columns:
        #             if column_name in result_keys:
        #                 result[ column_name ] = convert_units( result[ column_name ], 'deg', angle_units )
        
        # return result