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

image_extensions = [ '.png', '.jpg', '.jpeg', '.pdf', '.svg', '.eps', '.ps', '.tif', '.tiff', '.webp', '.gif', '.bmp' ]

def _png_path( filepath ):
    """
    Build the path of a .png file from the path provided by the user.

    Parameters
    ----------
    filepath : str or pathlib.Path
        Path provided by the user. If it ends with the extension of an image
        format, the extension is replaced.

    Returns
    -------
    pathlib.Path
        Path ending with '.png'.
    """
    filepath = Path( filepath )
    name = filepath.name
    
    if filepath.suffix.lower() in image_extensions:
        name = filepath.stem
    
    return filepath.parent / ( name + '.png' )

def _legend_covers_bars( ax, legend ):
    """
    Determine whether a legend overlaps any of the bars of a bar plot.
    
    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes that contain the bars.
    
    legend : matplotlib.legend.Legend
        Legend to be checked.
    
    Returns
    -------
    bool
        `True` if the legend overlaps at least one bar.
    """
    # The positions are only known after the figure is laid out
    ax.figure.draw_without_rendering()
    
    legend_box = legend.get_window_extent()
    bar_boxes = [ bar.get_window_extent() for bar in ax.patches ]
    
    return legend_box.count_overlaps( bar_boxes ) > 0

def _x_labels_overlap( ax, min_gap = 2 ):
    """
    Determine whether any of the x-axis tick labels of a plot overlap.
    
    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes that contain the labels.
    
    min_gap : float, optional
        Minimum separation required between two consecutive labels, in points
        (1/72 in). The default is 2.
    
    Returns
    -------
    bool
        `True` if at least two consecutive labels are closer than `min_gap`.
    """
    # The positions are only known after the figure is laid out
    ax.figure.draw_without_rendering()
    
    boxes = [ label.get_window_extent() for label in ax.get_xticklabels() if label.get_text() ]
    boxes.sort( key = lambda box : box.x0 )
    min_gap_pixels = min_gap * ax.figure.dpi / 72
    
    return any( right.x0 - left.x1 < min_gap_pixels for left, right in zip( boxes, boxes[ 1: ] ) )

@mpl.rc_context()
def power_heat_map(time, power, title, filepath, correct_time_change = False, show_time_changes = True, cmap = 'jet'):
    """
    Function to generate a yearly heat
    map of the power produced by a device or
    delivered to a thermal load.
    
    The function works under some constraints:
        
        - The data provided must encompass an entire year.
        - The number of data samples must be consistent with an 8760-hr year
          with an integer number of data samples per hour.
    
    The function generates a .png file.

    Parameters
    ----------
    time : `pd.DatetimeIndex https://pandas.pydata.org/docs/reference/api/pandas.DatetimeIndex.html`_
        Object defining the time to which
        each data sample corresponds. It is used exclusively to check whether
        the UTC offset of the local time changes during the year due to
        daylight saving time.
    
    power : `list <https://docs.python.org/3/builtins/stdtypes.html#list>`_ or `np.ndarray <https://numpy.org/devdocs/reference/generated/numpy.ndarray.html>`_
        1-dimensional yearly array of power values (in W). Its length must
        must be consistent with an 8760-hr year with an integer number of
        time steps per hour.
    
    title : str
        Title of the plot.
    
    filepath : str or `pathlib.Path <https://docs.python.org/3/library/pathlib.html#pathlib.Path>`_
        Name or path of the image that will be generated.
    
    correct_time_change : bool, optional
        If `True`, the clock time of the data shown in the vertical axis of the
        plot will be the local time. If `False`, all the data will be plotted
        with the same UTC offset. The UTC offset used is the UTC offset
        on January 1st. The default is `False`.
    
    show_time_changes : bool, optional
        If `True`, two vertical dashed lines will be rendered to show the days
        when time changes (i.e. changes in the UTC offset of the local) time
        occur. The default is True.
    
    cmap : `matplotlib.colors.Colormap <https://matplotlib.org/stable/api/_as_gen/matplotlib.colors.Colormap.html>`_ or `str <https://docs.python.org/3.15/builtins/stdtypes.html#str>`_, optional
        Either a Colormap or a valid string to generate one with the function
        `matplotlib.pyplot.get_cmap <https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.get_cmap.html>`_
        See `Choosing Colormaps in Matplotlib
        <https://matplotlib.org/stable/users/explain/colors/colormaps.html#choosing-colormaps-in-matplotlib>`_.
        For more information on the colormaps available and their names.
        The default is 'jet'.

    Returns
    -------
    None.

    """
    
    if not isinstance( time , pd.DatetimeIndex ):
        raise TypeError("heat_map: Argument 'time' must be an instance of pd.DatetimeIndex.")
    
    if not type( power ) in [ list, np.ndarray ]:
        raise TypeError("heat_map: Argument 'power' must be a list or numpy.ndarray.")
    
    if not len( time ) == len( power ):
        raise TypeError("heat_map: Arguments 'time' and 'power' must have the same length.")
    
    if not len( time )%8760 == 0:
        raise ValueError("heat_map: Dataset provided must encompass an entire year, and its length must be a multiple of 8760.")
    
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
    
    with plt.ioff():
        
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
        
        if not isinstance( cmap , mpl.colors.Colormap ):
            if type( cmap ) is not str:
                raise TypeError("power_heat_map: Argument 'cmap' must be either a string (type 'str') or an instance of matplotlib.colors.Colormap.")
            cmap = plt.get_cmap( cmap ).copy()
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
        
        filepath = _png_path( filepath )
        
        try:
            plt.savefig(filepath, bbox_inches='tight')
        finally:
            plt.close(fig)

def text_size(text, ax, renderer):
    """
    Auxiliary function for `instert_bar_label`.
    
    It determines the size of a text.

    """
    bbox_display = text.get_window_extent(renderer=renderer)
    bbox_data = bbox_display.transformed(ax.transData.inverted())
    width = bbox_data.width
    height = bbox_data.height
    return width, height

def instert_bar_label(ax, bar, renderer, string, fontsize_wanted, min_fontsize, fontsize_step, color):
    """
    Auxiliary function for `monthly_energy_share`.
    
    It determines whether an individual bar in the bar plot produced by than
    function is tall enough in order for the percentage label to fit in that bar.
    
    In the optimal case (the bar is taller than needed), the label is
    written vertically.
    
    If the bar is not tall enough for this, the label is written horizontally.
    In that case, the function determines the font size that fits the bar,
    considering its height.
    
    If a minimum fontsize is reached and the label still does not fit the bar,
    it is not written at all.

    """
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

@mpl.rc_context()
def monthly_energy_share(time, solar_power, conventional_power, filepath):
    """
    Function to generate a bar plot showing the monthly energy contributed
    by the solar energy system and by the conventional heater.
    
    The function works under some constraints:
        
        - The data provided must encompass an entire year.
        - The number of data samples must be consistent with an 8760-hr year
          with an integer number of data samples per hour.
    
    The function generates a .png file.
    
    Parameters
    ----------
    time : `pd.DatetimeIndex https://pandas.pydata.org/docs/reference/api/pandas.DatetimeIndex.html`_
        Object defining the time to which
        each data sample corresponds. It is used exclusively to check whether
        the UTC offset of the local time changes during the year due to
        daylight saving time.
    
    solar_power : `list <https://docs.python.org/3/builtins/stdtypes.html#list>`_ or `np.ndarray <https://numpy.org/devdocs/reference/generated/numpy.ndarray.html>`_
        1-dimensional yearly array of power (in W)
        contributed by the solar energy system.
        Its length must must be consistent with
        an 8760-hr year with an integer number of
        time steps per hour.
    
    conventional_power : `list <https://docs.python.org/3/builtins/stdtypes.html#list>`_ or `np.ndarray <https://numpy.org/devdocs/reference/generated/numpy.ndarray.html>`_
        1-dimensional yearly array of power (in W)
        contributed by the solar energy system.
        Its length must must be consistent with
        an 8760-hr year with an integer number of
        time steps per hour.
    
    filepath : str or `pathlib.Path <https://docs.python.org/3/library/pathlib.html#pathlib.Path>`_
        Name or path of the image that will be generated.

    Returns
    -------
    None.

    """
        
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
    
    with plt.ioff():
        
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
        
        filepath = _png_path( filepath )
        
        try:
            plt.savefig(filepath, bbox_inches='tight')
        finally:
            plt.close(fig)

def _fit_width_to_ratio( ax, ratio ):
    """
    Adjust the width of a figure so that its main axes have a given
    width-to-height ratio. The height of the figure is not modified.
    
    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes whose proportions are adjusted. Their figure must use the
        "constrained" layout.
    
    ratio : float
        Wanted ratio between the width and the height of the axes, not
        including labels, title or color bar.
    """
    
    fig = ax.figure
    
    # The space taken by the labels and the color bar is only known after the
    # layout is computed, so the width is corrected iteratively
    for _ in range( 10 ):
        fig.draw_without_rendering()
        box = ax.get_window_extent()
        excess = ( ratio * box.height - box.width ) / fig.dpi          # [in]
        if abs( excess ) < 0.005:
            break
        fig.set_figwidth( fig.get_figwidth() + excess )

def _grid_labels_fit( ax, cbar ):
    """
    Determine whether the texts of a 2D grid plot fit in the space available.
    
    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes that contain the grid.
    
    cbar : matplotlib.colorbar.Colorbar
        Color bar of the grid.
    
    Returns
    -------
    bool
        `True` if the title is not longer than the horizontal axis, every axis
        label (including the color bar's) multiplied by 1.05 is shorter than
        its axis, and the tick labels of the horizontal axis do not overlap.
    """
    
    # The sizes are only known after the figure is laid out
    ax.figure.draw_without_rendering()
    
    grid_box = ax.get_window_extent()
    cbar_box = cbar.ax.get_window_extent()
    
    return bool(
        ax.title.get_window_extent().width <= grid_box.width
        and 1.05 * ax.xaxis.label.get_window_extent().width < grid_box.width
        and 1.05 * ax.yaxis.label.get_window_extent().height < grid_box.height
        and 1.05 * cbar.ax.yaxis.label.get_window_extent().height < cbar_box.height
        and not _x_labels_overlap( ax ) )

@mpl.rc_context()
def _grid_2D_plot(
        
        parameter_values,
        grid,
        result_label,
        title,
        label_1,
        label_2,
        ax,
        filepath,
        cmap,
        rotate_xticks, ):
    
    if ax is not None:
        if not isinstance( ax, mpl.axes.Axes ):
            raise TypeError("GridResult.grid_2D_plot: Argument 'ax' must be an instance of matplotlib.axes.Axes.")
    
    if filepath is not None:
        if not ( type( filepath ) is str or isinstance( filepath, Path ) ):
            raise TypeError("GridResult.grid_2D_plot: Argument 'filepath' must be a string or an instance of pathlib.Path.")
    
    if cmap is None:
        cmap = plt.get_cmap( "viridis" ).copy()
    else:
        if not ( type(cmap) is str or isinstance( cmap, mpl.colors.Colormap ) ):
            raise TypeError("GridResult.grid_2D_plot: Argument 'cmap' must be a string or an instance of matplotlib.colors.Colormap.")
        if type( cmap ) is str:
            cmap = plt.get_cmap( cmap ).copy()
    
    max_ticks = 12
    max_ratio = 1.8                               # maximum width/height ratio of the grid
    
    # Font sizes used when the elements are small. They are the minimum allowed
    base_title_size = 14
    base_label_size = 12                          # axis and color bar labels
    base_tick_size = 10                           # axis and color bar ticks
    
    # The font sizes grow as ( square_size / base_square_size )**font_exponent
    base_square_size = 0.5                        # [in]
    font_exponent = 0.3
    
    values_y, values_x = parameter_values
    label_y, label_x = label_1, label_2
    
    # The parameter with more values always goes in the horizontal axis
    if len( values_y ) > len( values_x ):
        values_y, values_x = values_x, values_y
        label_y, label_x = label_x, label_y
        grid = np.transpose( grid )
    
    # Ratio that makes the grid's elements square, unless the grid gets too wide
    ratio = min( len( values_x ) / len( values_y ), max_ratio )
    
    with plt.ioff():
        
        if filepath is not None:
            
            # Set matplitlib to its default configuration
            mpl.rcdefaults()
        
        if ax is None:
            ax_provided = False
            dpi = 200 if filepath is not None else None
            _, ax = plt.subplots(figsize = (8,4.9), dpi = dpi, layout = "constrained" )
            
        else:
            ax_provided = True
        
        image = ax.matshow( grid, cmap = cmap, aspect = "auto" )
        
        cbar = ax.figure.colorbar( image, ax = ax )
        cbar.set_label( result_label )
        
        # matshow labels the axes with indices; show the parameter values instead
        rows = range(0, len( values_y ), int( np.ceil( len( values_y ) / max_ticks ) ) )
        cols = range(0, len( values_x ), int( np.ceil( len( values_x ) / max_ticks ) ) )
        ax.set_yticks(rows, [ f"{values_y[ i ]:.4g}" for i in rows ] )
        ax.set_xticks(cols, [ f"{values_x[ j ]:.4g}" for j in cols ] )
        ax.xaxis.set_ticks_position( "bottom" )
        ax.set_ylabel( label_y )
        ax.set_xlabel( label_x )
        ax.set_title( title, horizontalalignment = 'left', x = 0, y = 1.01 )
        
        if ax_provided:
            
            if rotate_xticks:
                ax.tick_params( axis = "x", labelrotation = 90 )
        
        else:
            
            def set_font_factor( factor ):
                # The same factor is used for every text, so the ratios between
                # their font sizes are constant
                ax.title.set_fontsize( base_title_size * factor )
                for axis in [ ax.xaxis, ax.yaxis, cbar.ax.yaxis ]:
                    axis.label.set_fontsize( base_label_size * factor )
                ax.tick_params( axis = "both", labelsize = base_tick_size * factor )
                cbar.ax.tick_params( labelsize = base_tick_size * factor )
                
                # The texts' size affects the space left for the grid
                _fit_width_to_ratio( ax, ratio )
            
            set_font_factor( 1 )
            
            # The rotation is decided with the minimum font sizes, so that
            # enlarging the texts never causes it
            if rotate_xticks or ( rotate_xticks is None and _x_labels_overlap( ax ) ):
                ax.tick_params( axis = "x", labelrotation = 90 )
                _fit_width_to_ratio( ax, ratio )
            
            # Geometric mean of the sides of the grid's elements [in]
            box = ax.get_window_extent()
            element_area = box.width * box.height / ( len( values_x ) * len( values_y ) )
            square_size = np.sqrt( element_area ) / ax.figure.dpi
            
            factor = max( square_size / base_square_size, 1 )**font_exponent
            
            if factor > 1:
                set_font_factor( factor )
                
                if not _grid_labels_fit( ax, cbar ):
                    # Find the largest factor for which the texts fit. If there
                    # is none, the minimum font sizes are used
                    lower, upper = 1, factor
                    while upper - lower > 0.01:
                        middle = ( lower + upper ) / 2
                        set_font_factor( middle )
                        if _grid_labels_fit( ax, cbar ):
                            lower = middle
                        else:
                            upper = middle
                    set_font_factor( lower )
        
        if filepath is not None:
            filepath = _png_path( filepath )
            
            try:
                plt.savefig(filepath, bbox_inches='tight')
            finally:
                plt.close( ax.figure )
        
        else:
            return ax
        
@mpl.rc_context()
def _bar_plot_1D(
        
        parameter_values,
        grid,
        y_label_name,
        parameter_name,
        fig_title,
        filepath,
        ax,
        rotate_xticks,
        
        ):
    """
    Function that generates a bar plot for a 1-dimensional `GridResult` instance.
    
    Parameters
    ----------
    parameter_values : list of float
        List of parameter values to which each bar corresponds.
    
    grid : list of float
        Result values to be plotted in the bars.
    
    y_label_name : str
        Label of the vertical axis of the plot.
    
    parameter_name : str
        Name of the parameter that was varied when generating the grid.
        It is rendered under the bars' labels, which correspond to the values
        that the parameter took during the grid's computing
    
    fig_title : str
        Title of the plot.
    
    filepath : str or pathlib.Path or NoneType
        Path of the image file that will be generated. If not provided, 
        a `matplotlib.axes.Axes` instance is returned.
    
    ax : `matplotlib.axes.Axes` or NoneType
        `Axes` instance where the plot will be drawn. Only valid when
        `filepath` is `None`. If neither `filepath` nor `ax` are provided,
        an instance of `matplotlib.axes.Axes` is created and returned.
    
    Returns
    -------
    matplotlib.axes.Axes or NoneType
        `Axes` instance where the plot was drawn, or `None` if `filepath` is
        provided.
    
    """
    
    if ax is not None:
        if not isinstance( ax, mpl.axes.Axes ):
            raise TypeError("GridResult.bar_plot: Argument 'ax' must be an instance of matplotlib.axes.Axes.")
    
    if filepath is not None:
        if not ( type( filepath ) is str or isinstance( filepath, Path ) ):
            raise TypeError("GridResult.bar_plot: Argument 'filepath' must be a string or an instance of pathlib.Path.")
    
    if len( parameter_values ) > 60:
        raise ValueError("GridResult.bar_plot: The grid must have at most 60 elements to draw a bar plot.")
    
    labels = [ f"{parameter_value:.4g}" for parameter_value in parameter_values ]
    x = np.arange( len( labels ) )
    bar_width = 0.6                               # share of each slot used by a bar
    
    with plt.ioff():
        
        if filepath is not None:
            
            # Set matplotlib to its default configuration
            mpl.rcdefaults()
            
        if ax is None:
            
            ax_provided = False
            
            char_width = 0.09                     # width of a label character at 10 pt [in]
            label_gap = 0.1                       # separation between labels [in]
            margins = 1                           # y-axis labels [in]
            min_width, max_width = 8, 16          # [in]
            height = 4.9                          # [in]
            
            label_space = max( len( label ) for label in labels ) * char_width + label_gap
            width = min( max( margins + len( labels ) * label_space, min_width ), max_width )
            
            dpi = 200 if filepath is not None else None
            
            _, ax = plt.subplots( figsize = ( width, height ), dpi = dpi, layout = "constrained" )
            
        else:
            ax_provided = True
        
        ax.bar( x, grid, bar_width, color = "tab:blue" )
        
        ax.set_xticks( x, labels )
        ax.set_xlabel( parameter_name )
        ax.set_ylabel( y_label_name )
        ax.set_title( fig_title, horizontalalignment = 'left', x = 0, y = 1.01 )
        
        if not ax_provided:
            title_fontsize = 20
            axis_label_fontsize = 16
            axis_tick_fontsize = 14
            
            ax.title.set_fontsize( title_fontsize )
            ax.xaxis.label.set_fontsize( axis_label_fontsize )
            ax.yaxis.label.set_fontsize( axis_label_fontsize )
            ax.tick_params( axis = "both", labelsize = axis_tick_fontsize )
        
        if rotate_xticks or ( rotate_xticks is None and ( not ax_provided ) and _x_labels_overlap( ax ) ):
            ax.tick_params( axis = "x", labelrotation = 90 )
        
        if filepath is not None:
            
            filepath = _png_path( filepath )
            
            try:
                plt.savefig( filepath, bbox_inches = 'tight' )
            finally:
                plt.close( ax.figure )
        
        else:
            return ax

@mpl.rc_context()
def _bar_plot_2D(
        
        parameter_names,
        parameter_values,
        grid,
        y_label_name,
        official_param_names,
        fig_title,
        filepath,
        ax,
        grouping_parameter,
        rotate_xticks,
        legend_outside, ):
    
    if ax is not None:
        if not isinstance( ax, mpl.axes.Axes ):
            raise TypeError("GridResult.bar_plot: Argument 'ax' must be an instance of matplotlib.axes.Axes.")
    
    if filepath is not None:
        if not ( type( filepath ) is str or isinstance( filepath, Path ) ):
            raise TypeError("GridResult.bar_plot: Argument 'filepath' must be a string or an instance of pathlib.Path.")
    
    if len( parameter_values[ 0 ] ) * len( parameter_values[ 1 ] ) > 60:
        raise ValueError("GridResult.bar_plot: The grid must have at most 60 elements to draw a bar plot. Use the method 'grid_2D_plot'.")
    
    if not ( grouping_parameter is None or type( grouping_parameter ) is str ):
        raise TypeError("GridResult.bar_plot: Argument 'grouping_parameter' must be a string.")
    
    if grouping_parameter is None:
        
        if len( parameter_values[ 0 ] ) <= len( parameter_values[ 1 ] ):
            if len( parameter_values[ 1 ] ) <= 12:
                grouping_parameter = parameter_names[ 0 ]
            else:
                grouping_parameter = parameter_names[ 1 ]
        else:
            if len( parameter_values[ 0 ] ) <= 12:
                grouping_parameter = parameter_names[ 1 ]
            else:
                grouping_parameter = parameter_names[ 0 ]
    
    else:
        if not grouping_parameter in parameter_names:
            raise ValueError( f"GridResult.bar_plot: Argument 'grouping_parameter' must be the name of one of the parameters varied during the grid computation: '{parameter_names[0]}' and '{parameter_names[1]}'." )
    
    if parameter_names.index( grouping_parameter ) == 0:
        
        groups = [ f"{parameter_value:.4g}" for parameter_value in parameter_values[ 0 ] ]

        x_axis_title = official_param_names[0]
        legend_title = official_param_names[1]
        series = [ ( f"{parameter_values[ 1 ][ j ]:.4g}", [ grid[ i ][ j ] for i in range( len( parameter_values[ 0 ] ) ) ] ) for j in range( len( parameter_values[ 1 ] ) ) ]
    
    else:
        
        groups = [ f"{parameter_value:.4g}" for parameter_value in parameter_values[ 1 ] ]

        x_axis_title = official_param_names[1]
        legend_title = official_param_names[0]
        series = [ ( f"{parameter_values[ 0 ][ j ]:.4g}", [ grid[ j ][ i ] for i in range( len( parameter_values[ 1 ] ) ) ] ) for j in range( len( parameter_values[ 0 ] ) ) ]
    
    if len( series ) > 12:
        raise ValueError("The maximum number of colors available (12) was surpassed. Do not provide the argument 'grouping_parameter'.")
    
    x = np.arange(len(groups))
    group_width = 0.7                         # share of each slot used by a group
    bar_fill = 0.85                           # share of each bar's space that is filled
    step = group_width / len(series)          # distance between bar centres
    
    with plt.ioff():
        
        if filepath is not None:
            
            # Set matplitlib to its default configuration
            mpl.rcdefaults()
        
        if ax is None:
            
            ax_provided = False
            
            bars_per_group = len( series )
            
            min_bar_width = 0.1               # thickness of the bars [in]
            char_width = 0.09                 # width of a label character at 10 pt [in]
            label_gap = 0.1                   # separation between group labels [in]
            margins = 2.2                     # y-axis labels and legend [in]
            min_width, max_width = 8, 16      # [in]
            height = 4.9                      # [in]
            
            bar_pitch = min_bar_width / bar_fill
            label_space = max( len( group ) for group in groups ) * char_width + label_gap
            
            group_space = max( bars_per_group * bar_pitch / group_width, label_space )
            width = margins + len( groups ) * group_space
            
            figsize = min( max( width, min_width ), max_width ), height
            
            dpi = 200 if filepath is not None else None
            
            _, ax = plt.subplots( figsize = figsize, dpi = dpi, layout = "constrained" )
        
        else:
            ax_provided = True
        
        colors = list(plt.cm.tab10.colors) + ["gold", "#1b3a5c"]
        
        ax.set_prop_cycle(color=colors)
        
        for i, (label, values) in enumerate(series):
            offset = (i - (len(series) - 1) / 2) * step
            ax.bar(x + offset, values, step * bar_fill, label=label)
        
        ax.set_xticks(x, groups)
        ax.set_xlabel(x_axis_title)
        ax.set_ylabel( y_label_name )
        ax.set_title( fig_title, horizontalalignment = 'left', x = 0, y = 1.01 )
        
        if not ax_provided:
            title_fontsize = 20
            axis_label_fontsize = 16
            axis_tick_fontsize = 14
            legend_fontsize = 14
            
            ax.title.set_fontsize( title_fontsize )
            ax.xaxis.label.set_fontsize( axis_label_fontsize )
            ax.yaxis.label.set_fontsize( axis_label_fontsize )
            ax.tick_params( axis = "both", labelsize = axis_tick_fontsize )
        
        else:
            legend_fontsize = mpl.rcParams[ "legend.fontsize" ]
            
        
        if rotate_xticks or ( rotate_xticks is None and ( not ax_provided ) and _x_labels_overlap( ax ) ):
            ax.tick_params( axis = "x", labelrotation = 90 )
                
        plot_legend = ax.legend( title = legend_title, alignment = "left", loc = "best", fontsize = legend_fontsize, title_fontsize = legend_fontsize )
        
        if legend_outside or ( legend_outside is None and ( not ax_provided ) and _legend_covers_bars( ax, plot_legend ) ):
            ax.legend( title = legend_title, alignment = "left", loc = "upper left", bbox_to_anchor = (1, 1), fontsize = legend_fontsize, title_fontsize = legend_fontsize )
        
        # The legend makes the axes narrower, so the labels must be checked again
        if rotate_xticks or ( rotate_xticks is None and ( not ax_provided ) and _x_labels_overlap( ax ) ):
            ax.tick_params( axis = "x", labelrotation = 90 )
        
        if filepath is not None:
            
            filepath = _png_path( filepath )
            
            try:
                plt.savefig(filepath, bbox_inches='tight')
            finally:
                plt.close( ax.figure )
            
        else:
            
            return ax

def _legend_covers_lines( ax, legend ):
    """
    Determine whether a legend overlaps any of the lines of a plot.
    
    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes that contain the lines.
    
    legend : matplotlib.legend.Legend
        Legend to be checked.
    
    Returns
    -------
    bool
        `True` if the legend overlaps at least one line or marker.
    """
    # The positions are only known after the figure is laid out
    ax.figure.draw_without_rendering()
    
    legend_box = legend.get_window_extent()
    
    for line in ax.lines:
        
        # Enlarge the box by the radius of the markers
        marker_radius = line.get_markersize() / 2 * ax.figure.dpi / 72
        box = legend_box.padded( marker_radius )
        path = line.get_path().transformed( line.get_transform() )
        
        if box.count_contains( path.vertices ) > 0 or path.intersects_bbox( box, filled = False ):
            return True
    
    return False

@mpl.rc_context()
def _plot_1D(
        
        parameter_values,
        grid,
        y_label_name,
        parameter_name,
        fig_title,
        filepath,
        ax,
        zero_baseline,
        rotate_xticks, ):
    """
    Function that generates an x-y plot for a 1-dimensional `GridResult` instance.
    
    Parameters
    ----------
    parameter_values : list of float
        List of parameter values, plotted along the x-axis.
    
    grid : list of float
        Result values, plotted along the y-axis.
    
    y_label_name : str
        Label of the vertical axis of the plot.
    
    parameter_name : str
        Name of the parameter that was varied when generating the grid.
        It is used as the label of the horizontal axis.
    
    fig_title : str
        Title of the plot.
    
    filepath : str or pathlib.Path or NoneType
        Path of the image file that will be generated. If not provided,
        a `matplotlib.axes.Axes` instance is returned.
    
    ax : matplotlib.axes.Axes or NoneType
        `Axes` instance where the plot will be drawn. Only valid when
        `filepath` is `None`. If neither `filepath` nor `ax` are provided,
        an instance of `matplotlib.axes.Axes` is created and returned.
    
    rotate_xticks : bool or NoneType
        Whether the labels of the x-axis are rotated. If `None`, they are
        rotated only when they overlap, unless `ax` is provided.
    
    Returns
    -------
    matplotlib.axes.Axes or NoneType
        `Axes` instance where the plot was drawn, or `None` if `filepath` is
        provided.
    """
    
    if ax is not None:
        if not isinstance( ax, mpl.axes.Axes ):
            raise TypeError("GridResult.plot: Argument 'ax' must be an instance of matplotlib.axes.Axes.")
    
    if filepath is not None:
        if not ( type( filepath ) is str or isinstance( filepath, Path ) ):
            raise TypeError("GridResult.plot: Argument 'filepath' must be a string or an instance of pathlib.Path.")
    
    with plt.ioff():
        
        if filepath is not None:
            
            # Set matplotlib to its default configuration
            mpl.rcdefaults()
        
        if ax is None:
            
            ax_provided = False
            dpi = 200 if filepath is not None else None
            _, ax = plt.subplots( figsize = ( 8, 4.9 ), dpi = dpi, layout = "constrained" )
        
            linewidth = 2.5
            markersize = 7
        
        else:
            ax_provided = True
            
            linewidth = mpl.rcParams[ "lines.linewidth" ]
            markersize = mpl.rcParams[ "lines.markersize" ]
        
        # In a user-provided Axes, follow its color cycle, so that several results can be compared
        color = None if ax_provided else "tab:blue"
        
        ax.plot( 
            parameter_values, grid,
            color = color, marker = "o",
            markersize = markersize,
            linewidth = linewidth )
        
        if zero_baseline:
            
            min_value = min( grid )
            max_value = max( grid )
            
            if min_value < 0 and max_value < 0:
                ax.set_ylim( top = 0 )
            elif min_value > 0 and max_value > 0:
                ax.set_ylim( bottom = 0 )
        
        ax.set_xlabel( parameter_name )
        ax.set_ylabel( y_label_name )
        ax.set_title( fig_title, horizontalalignment = 'left', x = 0, y = 1.01 )
        
        if not ax_provided:
            title_fontsize = 20
            axis_label_fontsize = 16
            axis_tick_fontsize = 14
            
            ax.title.set_fontsize( title_fontsize )
            ax.xaxis.label.set_fontsize( axis_label_fontsize )
            ax.yaxis.label.set_fontsize( axis_label_fontsize )
            ax.tick_params( axis = "both", labelsize = axis_tick_fontsize )
            
            # Avoid ticks such as 2.5 when all the parameter values are whole numbers
            if all( float( value ).is_integer() for value in parameter_values ):
                ax.locator_params( axis = "x", integer = True )
        
        if rotate_xticks:
            ax.tick_params( axis = "x", labelrotation = 90 )
        
        if filepath is not None:
            
            filepath = _png_path( filepath )
            
            try:
                plt.savefig( filepath, bbox_inches = 'tight' )
            finally:
                plt.close( ax.figure )
        
        else:
            return ax

@mpl.rc_context()
def _plot_2D(
        
        parameter_names,
        parameter_values,
        grid,
        y_label_name,
        official_param_names,
        fig_title,
        filepath,
        ax,
        x_axis_parameter,
        zero_baseline,
        rotate_xticks,
        legend_outside, ):
    """
    Function that generates an x-y plot for a 2-dimensional `GridResult` instance.
    
    One of the parameters is plotted along the x-axis, and each value of the
    other parameter is represented by a line of a different color.
    
    Parameters
    ----------
    parameter_names : list of str
        Names of the two parameters that were varied when generating the grid.
    
    parameter_values : list of list of float
        Values taken by each parameter.
    
    grid : list of list of float
        Result values. `grid[i][j]` corresponds to the i-th value of the first
        parameter and the j-th value of the second one.
    
    y_label_name : str
        Label of the vertical axis of the plot.
    
    official_param_names : list of str
        Names of the parameters as they are shown in the plot.
    
    fig_title : str
        Title of the plot.
    
    filepath : str or pathlib.Path or NoneType
        Path of the image file that will be generated. If not provided,
        a `matplotlib.axes.Axes` instance is returned.
    
    ax : matplotlib.axes.Axes or NoneType
        `Axes` instance where the plot will be drawn. Only valid when
        `filepath` is `None`. If neither `filepath` nor `ax` are provided,
        an instance of `matplotlib.axes.Axes` is created and returned.
    
    x_axis_parameter : str
        Name of the parameter plotted along the x-axis. It must be one of the
        names in `parameter_names`.
    
    rotate_xticks : bool or NoneType
        Whether the labels of the x-axis are rotated. If `None`, they are
        rotated only when they overlap, unless `ax` is provided.
    
    legend_outside : bool or NoneType
        Whether the legend is placed outside of the plot. If `None`, it is
        placed outside only when it would cover the lines, unless `ax` is
        provided.
    
    Returns
    -------
    matplotlib.axes.Axes or NoneType
        `Axes` instance where the plot was drawn, or `None` if `filepath` is
        provided.
    """
    if ax is not None:
        if not isinstance( ax, mpl.axes.Axes ):
            raise TypeError("GridResult.plot: Argument 'ax' must be an instance of matplotlib.axes.Axes.")
    
    if filepath is not None:
        if not ( type( filepath ) is str or isinstance( filepath, Path ) ):
            raise TypeError("GridResult.plot: Argument 'filepath' must be a string or an instance of pathlib.Path.")
    
    if type( x_axis_parameter ) is not str:
        raise TypeError("GridResult.plot: Argument 'x_axis_parameter' must be a string.")
    
    if not x_axis_parameter in parameter_names:
        raise ValueError( f"GridResult.plot: Argument 'x_axis_parameter' must be the name of one of the parameters varied during the grid computation: '{parameter_names[0]}' and '{parameter_names[1]}'." )
    
    if parameter_names.index( x_axis_parameter ) == 0:
        
        x = parameter_values[ 0 ]
        x_axis_title = official_param_names[ 0 ]
        legend_title = official_param_names[ 1 ]
        series = [ ( f"{parameter_values[ 1 ][ j ]:.4g}", [ grid[ i ][ j ] for i in range( len( parameter_values[ 0 ] ) ) ] ) for j in range( len( parameter_values[ 1 ] ) ) ]
    
    else:
        
        x = parameter_values[ 1 ]
        x_axis_title = official_param_names[ 1 ]
        legend_title = official_param_names[ 0 ]
        series = [ ( f"{parameter_values[ 0 ][ j ]:.4g}", [ grid[ j ][ i ] for i in range( len( parameter_values[ 1 ] ) ) ] ) for j in range( len( parameter_values[ 0 ] ) ) ]
    
    colors = list( plt.cm.tab10.colors ) + [ "gold", "#1b3a5c" ]
    
    if len( series ) > len( colors ):
        raise ValueError( f"GridResult.plot: The plot would need {len( series )} lines, but only {len( colors )} colors are available. Use the other parameter as 'x_axis_parameter', or use the method 'grid_2D_plot'." )
    
    with plt.ioff():
        
        if filepath is not None:
            
            # Set matplotlib to its default configuration
            mpl.rcdefaults()
        
        if ax is None:
            
            ax_provided = False
            dpi = 200 if filepath is not None else None
            _, ax = plt.subplots( figsize = ( 8, 4.9 ), dpi = dpi, layout = "constrained" )
            
            linewidth = 2.5
            markersize = 7
        
        else:
            ax_provided = True
            
            linewidth = mpl.rcParams[ "lines.linewidth" ]
            markersize = mpl.rcParams[ "lines.markersize" ]
        
        for color, ( label, values ) in zip( colors, series ):
            ax.plot( 
                
                x, values, color = color,
                marker = "o",
                linewidth = linewidth,
                markersize = markersize,
                label = label, )
            
        if zero_baseline:
            
            min_value = min( [ min( grid_row ) for grid_row in grid ] )
            max_value = max( [ max (grid_row ) for grid_row in grid ] )
            
            if min_value < 0 and max_value < 0:
                ax.set_ylim( top = 0 )
            elif min_value > 0 and max_value > 0:
                ax.set_ylim( bottom = 0 )
        
        ax.set_xlabel( x_axis_title )
        ax.set_ylabel( y_label_name )
        ax.set_title( fig_title, horizontalalignment = 'left', x = 0, y = 1.01 )
        
        if not ax_provided:
            title_fontsize = 20
            axis_label_fontsize = 16
            axis_tick_fontsize = 14
            legend_fontsize = 14
            
            ax.title.set_fontsize( title_fontsize )
            ax.xaxis.label.set_fontsize( axis_label_fontsize )
            ax.yaxis.label.set_fontsize( axis_label_fontsize )
            ax.tick_params( axis = "both", labelsize = axis_tick_fontsize )
            
            # Avoid ticks such as 2.5 when all the parameter values are whole numbers
            if all( float( value ).is_integer() for value in x ):
                ax.locator_params( axis = "x", integer = True )
                
        else:
            legend_fontsize = mpl.rcParams[ "legend.fontsize" ]
            
        
        if rotate_xticks:
            ax.tick_params( axis = "x", labelrotation = 90 )
        
        plot_legend = ax.legend( title = legend_title, alignment = "left", loc = "best", fontsize = legend_fontsize, title_fontsize = legend_fontsize )
        
        if legend_outside or ( legend_outside is None and ( not ax_provided ) and _legend_covers_lines( ax, plot_legend ) ):
            ax.legend( title = legend_title, alignment = "left", loc = "upper left", bbox_to_anchor = (1, 1), fontsize = legend_fontsize, title_fontsize = legend_fontsize )
        
        if filepath is not None:
            
            filepath = _png_path( filepath )
            
            try:
                plt.savefig( filepath, bbox_inches = 'tight' )
            finally:
                plt.close( ax.figure )
        
        else:
            return ax