Introduction
============

Overview
--------

`grfive` is a Python open source library for representing `GRIB
<https://confluence.ecmwf.int/display/UDOC/GRIB>`_ datasets with
`CF-netCDF <https://cfconventions.org/>`_-like structures that follow
the API of `pyfive <https://pyfive.readthedocs.io>`_, an HDF5 reader.
It is named to match `pyfive` and `umfive
<https://umfive.readthedocs.io>`_, and has no connection with a "GRIB
edition 5".

The contents of a GRIB dataset are mapped to a `grfive.File` object
that follows the `CF conventions <https://cfconventions.org/>`_ in
that it contains data variables (`grfive.DataVariable` objects);
dimensions and coordinate variables (`grfive.DimensionScale`
objects); and auxiliary coordinate, domain ancillary, bounds, and grid
mapping variables (`grfive.Variable` objects).

GRIB edition 1 and 2 datasets are read, and their messages grouped
into variables, with `earthkit-data
<https://earthkit-data.readthedocs.io>`_, which also supplies some of
the equivalent CF-netCDF metadata (standard names, units, long names
and horizontal coordinates). `grfive` uses these, with many additional
GRIB keys, to complete the CF interpretation from which the netCDF
view is built. See :ref:`GRIB` for details.

Variable data are read lazily, and lazy reads from the same GRIB
source are thread-safe.

A simple example
----------------

The dataset `tuv_pl.grib` (`download
<https://raw.githubusercontent.com/davidhassell/grfive/main/tests/data/tuv_pl.grib>`_)
contains temperature and the two wind components on 6 pressure levels
and a 7 by 12 latitude-longitude grid. This is read with `grfive` as
3 data variables with supporting metadata variables.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> f = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> list(f)  # The names of the variables
   ['level', 'latitude', 'longitude', 'bnds', 'member', 'forecast_reference_time', 'step', 'time', 'latitude_bnds', 'longitude_bnds', 't', 'u', 'v']
   >>> t = f['t']
   >>> t
   <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
   >>> t.attrs['standard_name'], t.attrs['units']
   ('air_temperature', 'kelvin')
   >>> t[0, :2, :3]  # Read a part of the data
   array([[272.56417847, 272.56417847, 272.56417847],
          [288.56417847, 296.56417847, 288.56417847]])
   >>> f['level'][...]
   array([1000,  850,  700,  500,  400,  300])
