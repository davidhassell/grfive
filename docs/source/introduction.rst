Introduction
============

Overview
--------

`grfive` is a Python open source library for representing `GRIB
<https://library.wmo.int/idurl/4/35625>`_ datasets with `CF-netCDF
<https://cfconventions.org/>`_ structures that follow the API of
`pyfive <https://pyfive.readthedocs.io>`_, an HDF5 reader.  It is
named to match `pyfive <https://pyfive.readthedocs.io>`_ and `umfive
<https://umfive.readthedocs.io>`_, and has no connection with a "GRIB
edition 5".

The contents of a GRIB dataset are mapped to a `grfive.File` object
that follows the `CF conventions <https://cfconventions.org/>`_ in
that it contains data variables (`grfive.DataVariable` objects);
dimensions and coordinate variables (`grfive.DimensionScale` objects);
and auxiliary coordinate, domain ancillary, bounds, and grid mapping
variables (`grfive.Variable` objects).

GRIB edition 1 and 2 datasets are read, and their messages grouped
into variables, with `earthkit-data
<https://earthkit-data.readthedocs.io>`_, which also supplies some of
the equivalent CF-netCDF metadata (standard names, units, long names
and horizontal coordinates). `grfive` uses these, with many additional
GRIB keys, to complete the CF interpretation from which the netCDF
view is built. See :ref:`CF-metadata` for details.

Variable data are read lazily, and lazy reads from the same GRIB
source are thread-safe.

A simple example
----------------

The dataset `tuv_pl.grib` (`download
<https://raw.githubusercontent.com/NCAS-CMS/grfive/main/tests/data/tuv_pl.grib>`_)
contains temperature and the two wind components on 6 pressure levels
and a 7 by 12 latitude-longitude grid. This is read with `grfive` as 3
data variables with supporting metadata variables.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g  # A one-line summary of the dataset
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> print(g)  # A longer summary of the dataset
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
       Data variables:
           t: <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
           u: <grfive.DataVariable: u, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
           v: <grfive.DataVariable: v, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
       Metadata variables:
           level: <grfive.DimensionScale: level, shape=(6,)>
           latitude: <grfive.DimensionScale: latitude, shape=(7,)>
           longitude: <grfive.DimensionScale: longitude, shape=(12,)>
           bnds: <grfive.DimensionScale: bnds, size=2>
           member: <grfive.Variable: member, shape=(), dimensions=()>
           forecast_reference_time: <grfive.Variable: forecast_reference_time, shape=(), dimensions=()>
           step: <grfive.Variable: step, shape=(), dimensions=()>
           time: <grfive.Variable: time, shape=(), dimensions=()>
           latitude_bnds: <grfive.Variable: latitude_bnds, shape=(7, 2), dimensions=(latitude, bnds)>
           longitude_bnds: <grfive.Variable: longitude_bnds, shape=(12, 2), dimensions=(longitude, bnds)>
   >>> t = g['t']  # Get a variable
   >>> t
   <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
   >>> t.attrs  # Get a variable's attributes
   {'DIMENSION_LIST': (('level',), ('latitude',), ('longitude',)),
    '_FillValue': np.float64(9.969209968386869e+36),
    'coordinates': 'member forecast_reference_time step time',
    'long_name': 'Temperature',
    'param': 't',
    'paramId': 130,
    'standard_name': 'air_temperature',
    'units': 'kelvin'}
   >>> t[0, :2, :3]  # Read a part of the data
   array([[272.56417847, 272.56417847, 272.56417847],
          [288.56417847, 296.56417847, 288.56417847]])
   >>> g['level'][...]
   array([1000,  850,  700,  500,  400,  300])

Limitations
-----------

* GRIB1 is supported on a best-effort basis, since it has less
  metadata to build CF from.

* A soil layer whose message has no lower bound (``bottomLevel``
  missing) gets no depth coordinate or bounds, and its variable has no
  depth in its ``coordinates`` attribute. This happens in GRIB1 ECMWF
  data for the deepest layer (e.g. 100-289 cm), whose bound does not
  fit in GRIB1. It is deliberate: a CF coordinate variable can not
  contain missing values.

* Some horizontal grids are only partly described, or need extra
  files. See :ref:`Horizontal-grids`.

* GRIB2 messages that contain more than one field (repeated data
  sections) are not supported. Such messages are rare, and are
  expected to be read as only their first field, or not at all. Files
  with one field per message are unaffected.
