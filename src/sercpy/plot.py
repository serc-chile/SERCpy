# -*- coding: utf-8 -*-
"""
Created on Mon Dec 14 11:04:43 2026

@author: Adrian Riebel Brummer
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1 import make_axes_locatable
from .core import monthly_cummulated_days
import numpy as np
import pandas as pd
from pathlib import Path

def find_utc_offset_changes( dates ):
    """
    Find the days of the year on which the UTC offset changes.

    Each ``pd.Timestamp`` in `dates` is compared with the one before it.
    When its UTC offset differs, the change is reported on the local
    calendar day of the first timestamp that has the new offset.

    Parameters
    ----------
    dates : pd.DatetimeIndex
        Time-zone-aware index, in chronological order (for example a full
        year of hourly data).

    Returns
    -------
    list of int
        Zero-based days of the year (0 = 1 January, 364 = 31 December in a
        non-leap year) on which the offset changes, in the order they
        occur. With daylight saving time a full year usually gives two
        values. Returns an empty list if the offset never changes.

    Raises
    ------
    TypeError
        If `dates` is not a ``pd.DatetimeIndex``.
    ValueError
        If `dates` has no time zone, since naive timestamps have no
        UTC offset.

    Examples
    --------
    >>> idx = pd.date_range("2025-01-01", "2025-12-31 23:00", freq="h",
    ...                     tz="Europe/Madrid")
    >>> find_utc_offset_changes(idx)
    [88, 298]
    >>> utc = pd.date_range("2025-01-01", "2025-12-31 23:00", freq="h",
    ...                     tz="UTC")
    >>> find_utc_offset_changes(utc)
    []
    """
    if not isinstance(dates, pd.DatetimeIndex):
        raise TypeError(f"`dates` must be a pd.DatetimeIndex, got {type(dates).__name__}")
    if dates.tz is None:
        raise ValueError("`dates` has no time zone, so it has no UTC offsets to compare")

    changes = []
    previous_offset = None
    for ts in dates:
        offset = ts.utcoffset()
        if previous_offset is not None and offset != previous_offset:
            changes.append(ts.dayofyear - 1)
        previous_offset = offset
    return changes

def power_heat_map(time, power, title, filepath, correct_time_change = False, show_time_changes = True, cmap_name = 'jet', invert_cmap = False):
    '''
    Función para generar un "mapa" de alguna variable (con las horas del día en el eje vertical y los días del año en el eje horizontal)

    Parámetros:
        - Curve : Lista de datos de la variable a plotear. Debe ser de un largo divisible en 8760 (cantidad de horas en un año).
        - title : Título de la figura
        - filename : Nombre del archivo (imagen) con el que se guardará el plot.

    Retorna:
        - None
    '''
    
    if not isinstance( time , pd.DatetimeIndex ):
        raise TypeError("heat_map: Argument 'time' must be an instance of pd.DatetimeIndex.")
    
    if not type( power ) in [ list, np.ndarray ]:
        raise TypeError("heat_map: Argument 'power' must be a list or numpy.ndarray.")
    
    if not len( time ) == len( power ):
        raise TypeError("heat_map: Arguments 'time' and 'power' must have the same length.")
    
    if not len( time )%8760 == 0:
        raise ValueError("heat_map: Dataset provided must encompass an entire year, and its length must be a multiple of 8760.")
    
    # Save current matplotlib configuration
    current_matplotlib_configuration = mpl.rcParams.copy()
    
    # Set matplitlib to its default configuration
    mpl.rcdefaults()
        
    first_time_stamp = time[0]
    
    if not ( first_time_stamp.month == 1 and first_time_stamp.day == 1 and first_time_stamp.hour == 0 and first_time_stamp.minute == 0 ):
        raise ValueError("heat_map: First Timestamp in 'time' must correspond to January 1st at 00:00.")
    
    time_steps_per_hour = len( time ) // 8760
    time_steps_per_day = time_steps_per_hour * 24
    
    # Determine whether the time changes during the year (daylight saving time)
    if first_time_stamp.utcoffset() is None:
        has_time_changes = False
    else:
        
        utc_offset_seconds = np.asarray(  [ timestamp.utcoffset().total_seconds() for timestamp in time ] )
        utc_offset_breaks = utc_offset_seconds[1:] != utc_offset_seconds[:-1]
        utc_offset_change_indexes = np.flatnonzero( utc_offset_breaks ) + 1
        
        if not len( utc_offset_change_indexes ) in [ 0, 2 ]:
            raise ValueError("heat_map: It is expected to find 0 or 2 shift of UTC offset during the year.")
        
        utc_offset_change_indexes = utc_offset_change_indexes.astype(int).tolist()
        has_time_changes =  len( utc_offset_change_indexes ) == 2
    
    if not has_time_changes:
        y_axis_name = 'Time'
        correct_time_change = False
    else:
        if correct_time_change:
            y_axis_name = 'Local time'
        else:
            from .meteo_profile import MeteoProfile
            y_axis_name = f"Time ({MeteoProfile.utc_offset_num_to_str( utc_offset_seconds[0] / 3600 ) })"
    
    if max( power ) < 2000:
        factor = 1
        units = 'W'
    elif max( power ) >= 2000 and max( power ) < 2000000:
        factor = 1e-3
        units = 'kW'
    elif max( power ) >= 2000000 and max( power ) < 2000000000:
        factor = 1e-6
        units = 'MW'
    else:
        factor = 1e-9
        units = 'GW'
    power = [ factor*power[i] for i in range( len( power ) ) ]
    
    plt.ioff()
    yticks = [ 0, int(time_steps_per_day/6), int(time_steps_per_day/3),
               int(time_steps_per_day/2), int(time_steps_per_day*2/3),
               int(time_steps_per_day*5/6), time_steps_per_day ]
    yticks = [ y - 0.5 for y in yticks ]
    ylabels = [ '0:00' , '4:00' , '8:00' , '12:00' , '16:00' , '20:00' , '24:00' ]
    
    if not correct_time_change:
        Matrix = [ power[ day_start : day_start + time_steps_per_day ] for day_start in range( 0, len( power ), time_steps_per_day ) ]
    
    else:
        time_steps_shift = int( np.round( time_steps_per_hour * ( utc_offset_seconds[ 0 ] - utc_offset_seconds[ utc_offset_change_indexes[ 0 ] ] ) / 3600 ) )
        
        Matrix = []
        day_list = []
        for t, timestamp in enumerate( time ):
            
            if t < utc_offset_change_indexes[0] or t >= utc_offset_change_indexes[1]:
                day_list.append( power[ t ] )
            else:
                day_list.append( power[ t + time_steps_shift ] )
            
            if len( day_list ) == time_steps_per_day:
                
                Matrix.append( day_list )
                day_list = []
    
    Matrix = np.array( Matrix )
    Matrix = np.transpose( Matrix )
    SortedMatrix = sorted( list( Matrix.flatten() ) )
    vmax = SortedMatrix[ int( len(SortedMatrix)*0.99 ) ]
    fig = plt.figure(figsize = (8,4.9), dpi = 200)
    ax = plt.gca()
    if invert_cmap:
        cmap_name = cmap_name + '_r'
    cmap = plt.get_cmap( cmap_name ).copy()
    cmap.set_bad('white',1.)
    im = ax.matshow(Matrix, aspect = 'auto', cmap = cmap, vmin = 0, vmax = vmax, origin = 'lower')
    if show_time_changes and has_time_changes:
        ax.axvline( utc_offset_change_indexes[0] / time_steps_per_day , color = "magenta", linestyle="--", linewidth = 1.7, label = 'Time changes' )
        ax.axvline( utc_offset_change_indexes[1] / time_steps_per_day , color = "magenta", linestyle="--", linewidth = 1.7 )
        ax.legend( bbox_to_anchor = ( 1.05 , 1.103 ) )
    divider = make_axes_locatable(ax)
    cax = divider.append_axes("right", size="5%", pad=0.2)
    plt.colorbar(im, cax=cax).set_label( label = f'Power [{units}]', size = 12 )
    ax.set_yticks(yticks, ylabels, fontsize = 10)
    midpoints = [ ( monthly_cummulated_days[month]  + monthly_cummulated_days[ month + 1 ])/2 for month in range(12) ]
    # Set month names at midpoints
    month_names = [ 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec' ]
    ax.set_xticks( monthly_cummulated_days[ :-1 ] + [364] )
    ax.set_xticks(midpoints, minor=True)
    ax.set_xticklabels(month_names, minor=True, fontsize = 10)
    ax.set_xticklabels([])
    ax.tick_params(axis='x', which='major', length=6)
    ax.tick_params(axis='x', which='minor', length=0)
    ax.xaxis.set_ticks_position('bottom')
    ax.xaxis.set_label_position('bottom')
    ax.set_ylabel(y_axis_name, fontsize = 12)
    ax.set_title(title, fontsize = 14, horizontalalignment = 'left', x = 0, y = 1.01)
    
    filepath = Path( Path( filepath ).parent / ( Path( filepath ).stem + '.png' ) )
    
    plt.savefig(filepath, bbox_inches='tight')
    
    plt.close(fig)
    
    # Restore matplotlib to its previous configuration
    mpl.rcParams.update( current_matplotlib_configuration )


def text_size(text, ax, renderer):
    bbox_display = text.get_window_extent(renderer=renderer)
    bbox_data = bbox_display.transformed(ax.transData.inverted())
    width = bbox_data.width
    height = bbox_data.height
    return width, height

def instert_bar_label(ax, bar, renderer, string, fontsize_wanted, min_fontsize, fontsize_step, color):
    x0, y0 = bar.get_xy()[0], bar.get_xy()[1]
    bar_width = bar.get_width()
    bar_height = bar.get_height()
    new_text = ax.text( x0, y0, string, fontsize = fontsize_wanted, color = color, rotation = 90 )
    text_width, text_height = text_size( new_text, ax, renderer )
    if text_height <= bar_height*0.95:
        new_text.remove()
        new_text = ax.text( x0 + bar_width/2, y0 + bar_height/2, string, fontsize = fontsize_wanted, horizontalalignment = 'center', verticalalignment = 'center' , color = color, rotation = 90 )
        return
    fontsize = fontsize_wanted
    while True:
        new_text.remove()
        new_text = ax.text( x0, y0, string, fontsize = fontsize, color = color )
        text_width, text_height = text_size( new_text, ax, renderer )
        if text_width <= bar_width*0.95 and text_height <= bar_height*0.95:
            add_text = True
            break
        if fontsize == min_fontsize:
            add_text = False
            break
        fontsize = max([ fontsize - fontsize_step, min_fontsize ])
    new_text.remove()
    if add_text:
        ax.text( x0 + bar_width/2, y0 + bar_height/2, string, fontsize = fontsize, horizontalalignment = 'center', verticalalignment = 'center_baseline' , color = color )

def monthly_energy_share(time, solar_power, conventional_power, filepath):
        
    if not isinstance( time , pd.DatetimeIndex ):
        raise TypeError("monthly_energy_share: Argument 'time' must be an instance of pd.DatetimeIndex.")
    
    if not type( solar_power ) in [ list, np.ndarray ]:
        raise TypeError("monthly_energy_share: Argument 'solar_power' must be a list or numpy.ndarray.")
    
    if not type( conventional_power ) in [ list, np.ndarray ]:
        raise TypeError("monthly_energy_share: Argument 'conventional_power' must be a list or numpy.ndarray.")
    
    if not len( time ) == len( solar_power ):
        raise TypeError("monthly_energy_share: Arguments 'time' and 'solar_power' must have the same length.")
        
    if not len( solar_power ) == len( conventional_power ):
        raise TypeError("monthly_energy_share: Arguments 'solar_power' and 'conventional_power' must have the same length.")
    
    if not len( time )%8760 == 0:
        raise ValueError("monthly_energy_share: Dataset provided must encompass an entire year, and its length must be a multiple of 8760.")
    
    # Save current matplotlib configuration
    current_matplotlib_configuration = mpl.rcParams.copy()
    
    # Set matplitlib to its default configuration
    mpl.rcdefaults()
    
    time_steps_per_hour = len( time ) // 8760
    time_step_s = 3600 / time_steps_per_hour
    
    solar_power_array = np.asarray( solar_power )
    conventional_power_array = np.asarray( conventional_power )
    
    solar_monthly_energies_J = [ ]
    boiler_monthly_energies_J = [ ]
    
    for month in range( 1, 13 ):
        
        mask = time.month == month
        
        solar_monthly_energies_J.append( float( time_step_s * np.sum( solar_power_array, where = mask ) ) )
        boiler_monthly_energies_J.append( float(  time_step_s * np.sum( conventional_power_array, where = mask ) ) )
    
    solar_monthly_energies_kWh = [ energy / 3.6e6 for energy in solar_monthly_energies_J  ]
    boiler_monthly_energies_kWh = [ energy / 3.6e6 for energy in boiler_monthly_energies_J  ]
    total_monthly_energies = [ boiler_monthly_energies_kWh[i] + solar_monthly_energies_kWh[i] for i in range( len( boiler_monthly_energies_kWh ) ) ]
    if max( total_monthly_energies ) < 5000:
        factor = 1
        units = 'kWh'
    elif max( total_monthly_energies ) >= 5000 and max( total_monthly_energies ) < 5000000:
        factor = 1e-3
        units = 'MWh'
    else:
        factor = 1e-6
        units = 'GWh'
    boiler_monthly_energies = [ factor * energy for energy in boiler_monthly_energies_kWh ]
    solar_monthly_energies = [ factor * energy for energy in solar_monthly_energies_kWh ]
    plt.ioff()
    fig, ax = plt.subplots(figsize = (13,8), dpi = 300)
    renderer = fig.canvas.get_renderer()
    solar_bars = ax.bar(range(1,13), solar_monthly_energies, tick_label = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], color = 'gold', label = 'Solar')
    boiler_bars = ax.bar(range(1,13), boiler_monthly_energies, bottom = solar_monthly_energies, color = 'dodgerblue', label = 'Conventional' )
    bar_sums = [ boiler_monthly_energies[i] + solar_monthly_energies[i] for i in range( len( boiler_monthly_energies ) ) ]
    ax.set_ylim([ 0, max( bar_sums )*1.04 ])
    solar_bar_labels = [ float( np.round( 100*( solar_monthly_energies[i]/( boiler_monthly_energies[i] + solar_monthly_energies[i] ) ) , 1 ) ) for i in range( len( solar_monthly_energies ) ) ]
    boiler_bar_labels = [ float( np.round( 100*(1 - solar_bar_labels[i]/100) , 1 ) ) for i in range( len( solar_bar_labels ) ) ]
    for i, bar in enumerate( boiler_bars ):
        instert_bar_label( ax, bar, renderer, str(boiler_bar_labels[i]) + '%', fontsize_wanted = 14, min_fontsize = 8, fontsize_step = 0.1, color = 'white' )
    for i, bar in enumerate( solar_bars ):
        instert_bar_label( ax, bar, renderer, str(solar_bar_labels[i]) + '%', fontsize_wanted = 14, min_fontsize = 8, fontsize_step = 0.1, color = 'black' )
    plt.xticks( fontsize = 18 )
    plt.yticks( fontsize = 14 )
    plt.title( 'Monthly energy contributions', horizontalalignment = 'left', x = 0, y = 1.01, fontsize = 20 )
    plt.ylabel( f'Energy [{units}]', fontsize = 18 )
    plt.legend(framealpha = 1, bbox_to_anchor = (1, 1.08), ncol = 2, fontsize = 14)
    
    filepath = Path( Path( filepath ).parent / ( Path( filepath ).stem + '.png' ) )
    
    plt.savefig(filepath, bbox_inches='tight')
    
    plt.close(fig)
    
    # Restore matplotlib to its previous configuration
    mpl.rcParams.update( current_matplotlib_configuration )