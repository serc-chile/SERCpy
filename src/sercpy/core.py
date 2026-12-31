# -*- coding: utf-8 -*-
"""
Created on Mon Aug 17 12:33:21 2026

@author: Adrian Riebel Brummer
"""

import numbers
import inspect
import numpy as np

weekday_names = [ "Monday", "Tuesday", "Wednesday", "Thursay", "Friday", "Saturday", "Sunday" ]
month_days = [ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 ]
monthly_cummulated_days = [ 0 ] + [ sum([ month_days[i] for i in range(m + 1)  ]) for m in range(len(month_days)) ]
month_names = {
    
    0: 'January',
    1: 'February',
    2: 'March',
    3: 'April',
    4: 'May',
    5: 'June',
    6: 'July',
    7: 'August',
    8: 'September',
    9: 'October',
    10: 'November',
    11: 'December',
    
    }

def _mean_squared_error(list_1, list_2):
    """
    Function that computes the mean squared error between two lists of the same length.

    Parameters
    ----------
    list_1 : list
        First list.
    list_2 : list
        Second list.

    Raises
    ------
    ValueError
        When the arguments are not two lists of the same length, or their length
        is equal to zero.

    Returns
    -------
    float
        MSE result.

    """
    if len( list_1 ) != len( list_2 ) or len( list_1 ) == 0:
        raise ValueError("core._mean_squared_error: Arguments of the funcion must be two lists of the same length ( > 0 ).")
    return sum( [ ( x - y )**2 for x, y in zip( list_1, list_2 ) ] ) / len( list_1 )

def _is_integer( value ):
    
    """
    Check whether a value represents an integer number.

    Parameters
    ----------
    value : Any
        Value to check.

    Returns
    -------
    bool
        True if `x` is an integer type (e.g. ``int``, ``numpy.int64``) or a
        number with no fractional part (e.g. ``3.0``). False otherwise,
        including for booleans and objects that can't be converted to float.
    """
    if isinstance( value, bool):
        return False
    if isinstance( value, numbers.Integral ):
        return True
    if isinstance( value, numbers.Real ):
        return float( value ).is_integer()
    return False

def _is_number(obj):
    """Check whether an object is a real or NumPy number.

    Parameters
    ----------
    obj : object
        Object to check.

    Returns
    -------
    bool
        True if the object is an int, a float or a NumPy number.
    """
    return isinstance(obj, (int, float, np.number)) and not isinstance(obj, bool)

def _numprops_to_dict(obj):
    """Return the properties of an object and their current values.

    Parameters
    ----------
    obj : object
        Instance whose properties will be read.

    Returns
    -------
    dict
        Property names as keys and property values as values.
    """
    
    return {
        name: value
        for name, _ in inspect.getmembers(type( obj ), lambda m: isinstance( m, property ) )
        if _is_number(value := getattr( obj, name) )
    }