.. _CF-netCDF-structure:

CF-netCDF structure
===================

The contents of a GRIB dataset are mapped to a `grfive.File` object
that follows the `CF conventions <https://cfconventions.org/>`_ in
that it contains data variables (`grfive.DataVariable` objects); and
metadata variables comprising dimensions and coordinate variables
(`grfive.DimensionScale` objects), and auxiliary coordinate, domain
ancillary, bounds, and grid mapping variables (`grfive.Variable`
objects).

The examples in this section use the `tuv_pl.grib` dataset (`download
<https://raw.githubusercontent.com/NCAS-CMS/grfive/main/tests/data/tuv_pl.grib>`_).

.. _CF-metadata:

CF metadata
-----------

GRIB edition 1 and 2 datasets are read with `earthkit-data
<https://earthkit-data.readthedocs.io>`_. The fields of a GRIB dataset
are combined into N-d variables, and described with CF metadata, so
that the result is a netCDF-view of the GRIB. The coordinates, bounds,
cell methods, grid mappings, valid time and time encoding are created
by `grfive` from the GRIB metadata, so that they follow the CF
conventions as far as possible. Coordinates and bounds are not
guessed, with one exception: GRIB defines grid points, not cells, so
the cell bounds of equally spaced 1-d horizontal coordinates are
assumed to be the mid-points between neighbouring points (latitude
bounds are clipped to the poles). No bounds are created for unequally
spaced coordinates, and the ``derive_bounds`` mapping option can be set
to `False` to omit the assumed bounds altogether. Time and vertical
bounds are described by the GRIB metadata, and are always created.

Horizontal grids are described in :ref:`Horizontal-grids`.

.. _CF-attributes:

CF attributes
-------------

The following `CF
<https://cfconventions.org/cf-conventions/cf-conventions.html>`_
attributes, derived from the GRIB keys of the messages, are added to
the output variables, or as global attributes, where possible and
appropriate:

=================  ========================================================
CF attribute       CF variable/global usage
=================  ========================================================
``_FillValue``     Data
``axis``           Coordinate, Auxiliary coordinate
``bounds``         Coordinate
``calendar``       Coordinate, Auxiliary coordinate
``Conventions``    Global
``coordinates``    Data
``cell_methods``   Data
``grid_mapping``   Data
``long_name``      Data, Coordinate, Auxiliary coordinate
``positive``       Coordinate
``standard_name``  Data, Coordinate, Auxiliary coordinate
``units``          Data, Coordinate, Auxiliary coordinate
=================  ========================================================

See :ref:`CF-metadata` for details of how these are derived.

.. _GRIB-attributes:

GRIB attributes
---------------

In addition to the CF attributes, some GRIB keys are added as global
attributes (such as ``class``, ``stream``, ``type`` and ``expver``,
for datasets from ECMWF's MARS archive), and some are added to data
variables (such as ``param`` and ``paramId``) and coordinate variables
(such as ``level_type``).

.. _Dataset:

Dataset
-------

A GRIB dataset is mapped to a `grfive.File` object.

Dataset definition
^^^^^^^^^^^^^^^^^^

A dataset can be passed to `grfive.File` with one of the following
dataset definitions:

- A string-like path name of a local dataset (such as a `str` or
  `pathlib.Path` instance), or a ``file://`` URI.

- An ``http(s)://`` or ``ftp://`` URL, or an `fsspec` URI or
  ``OpenFile`` object, that accesses a remote dataset.

- Raw bytes, or an open binary stream, such as a `io.BufferedReader`
  instance.

  The GRIB messages need random access, so a stream, raw bytes, or an
  ``fsspec`` object or URI (other than ``http(s)://`` or ``ftp://``) is
  first copied, in chunks, to a temporary file in the `earthkit.data`
  user cache directory (the ``user-cache-directory`` setting). The
  file is deleted when nothing can read from it any more, which is
  after the `grfive.File` and all of its arrays have been
  garbage collected. Nothing is copied for a local file that is open
  at its start, or for a local path. An ``http(s)://`` or ``ftp://``
  URL is downloaded by `earthkit.data` to its own cache.

  `earthkit.data` may keep the file open after it has been deleted,
  in which case the disk space is only released when it closes it
  (at the latest when the process exits). On Windows, a file that is
  still open can't be deleted, so it is left in the cache directory.

- An `earthkit.data.FieldList` or `earthkit.data.Source` (such as the
  result of `earthkit.data.from_source`), or a sequence of
  `earthkit.data.Field` objects (the fields of a
  `earthkit.data.FieldList`).

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> g.filename
   'tuv_pl.grib'

.. _Options:

Dataset options
^^^^^^^^^^^^^^^

Options for reading GRIB are provided with the ``mapping``,
``from_source_options`` and ``profile_options`` parameters of
`grfive.File`. These are, respectively, the options for the mapping to
CF (``mapping``), for `earthkit.data.from_source`
(``from_source_options``), and for the `earthkit.data` xarray engine
profile that decides which GRIB keys define the dimensions
(``profile_options``). For example:

.. code-block:: python
   :caption: Example

   >>> g = grfive.File(
   ...     "era5.grib",
   ...     mapping={"calendar": "365_day"},
   ...     profile_options={"name": "mars", "extra_dims": ["step"]},
   ... )

See `grfive.File` for all of the options.

When `xnetcdf` opens a GRIB dataset, the same options are provided by
its ``grfive_options`` parameter. See :ref:`Use-with-xnetcdf`.

Dataset indexing
^^^^^^^^^^^^^^^^

A data or metadata variable object can be accessed by indexing a
`grfive.File` instance with the variable's name.

The name can be provided with or without a leading ``/`` character.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> print(g)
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
   >>> g['t']
   <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
   >>> g['/t']
   <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
   >>> g['level']
   <grfive.DimensionScale: level, shape=(6,)>

Dataset attributes
^^^^^^^^^^^^^^^^^^

The attributes of a `grfive.File` instance are accessed with the
`attrs` attribute.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> g.attrs  # Get the attributes
   {'class': 'od',
    'stream': 'oper',
    'type': 'an',
    'expver': '0001',
    'date': 20180801,
    'time': 1200,
    'domain': 'g',
    'number': 0,
    'Conventions': 'CF-1.13',
    'institution': 'ECMWF'}

Dataset variables
^^^^^^^^^^^^^^^^^

The data and and metadata variables of a `grfive.File` instance are
accessed with the `~grfive.File.data_variables`,
`~grfive.File.metadata_variables`, and `~grfive.File.variables`
attributes.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> g.data_variables  # Data variables
   {'t': <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>,
    'u': <grfive.DataVariable: u, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>,
    'v': <grfive.DataVariable: v, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>}
   >>> g.metadata_variables  # Metadata variables
   {'level': <grfive.DimensionScale: level, shape=(6,)>,
    'latitude': <grfive.DimensionScale: latitude, shape=(7,)>,
    'longitude': <grfive.DimensionScale: longitude, shape=(12,)>,
    'bnds': <grfive.DimensionScale: bnds, size=2>,
    'member': <grfive.Variable: member, shape=(), dimensions=()>,
    'forecast_reference_time': <grfive.Variable: forecast_reference_time, shape=(), dimensions=()>,
    'step': <grfive.Variable: step, shape=(), dimensions=()>,
    'time': <grfive.Variable: time, shape=(), dimensions=()>,
    'latitude_bnds': <grfive.Variable: latitude_bnds, shape=(7, 2), dimensions=(latitude, bnds)>,
    'longitude_bnds': <grfive.Variable: longitude_bnds, shape=(12, 2), dimensions=(longitude, bnds)>}

The `~grfive.File.variables` attribute contains both the data and the
metadata variables, keyed by their names.

Dataset dimensions
^^^^^^^^^^^^^^^^^^

Dimensions are defined by the subset of metadata variables that are
`grfive.DimensionScale` objects, and are accessed with the
`~grfive.File.dimension_variables` attribute.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> g.dimension_variables  # Dimension variables
   {'level': <grfive.DimensionScale: level, shape=(6,)>,
    'latitude': <grfive.DimensionScale: latitude, shape=(7,)>,
    'longitude': <grfive.DimensionScale: longitude, shape=(12,)>,
    'bnds': <grfive.DimensionScale: bnds, size=2>}

A `grfive.DimensionScale` dimension metadata variable may also define
a coordinate data array for the dimension.

.. code-block:: python
   :caption: Example

   >>> g['bnds'].has_coordinates
   False
   >>> g['level'].has_coordinates
   True
   >>> g['level'][...]
   array([1000,  850,  700,  500,  400,  300])

Data and metadata variables
---------------------------

Variable name
^^^^^^^^^^^^^

The name of a data or metadata variable instance is accessed with the
`!name` attribute.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> g['t'].name
   't'
   >>> g['level'].name
   'level'

.. _Variable-data-and-indexing:

Variable data and indexing
^^^^^^^^^^^^^^^^^^^^^^^^^^

The data array of a data or metadata variable is accessed by direct
indexing, following the same indexing rules as `pyfive`.

The requested subspace is always returned as a `numpy` array. The
data of a data variable are read lazily, and only the GRIB messages
that are needed for the requested subspace are read.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> z = g['level']  # Select a metadata variable
   >>> z.shape
   (6,)
   >>> z[...]
   array([1000,  850,  700,  500,  400,  300])
   >>> y = g['latitude']
   >>> y.shape
   (7,)
   >>> y[:4]
   array([90., 60., 30.,  0.])
   >>> t = g['t']  # Select a data variable
   >>> t.shape
   (6, 7, 12)
   >>> g[::-2, 0, [1, 3, 4]]
   array([[226.65315247, 226.65315247, 226.65315247],
          [255.84306335, 255.84306335, 255.84306335],
          [272.53916931, 272.53916931, 272.53916931]])

.. _Variable-attributes:

Variable attributes
^^^^^^^^^^^^^^^^^^^

The attributes of a data or metadata variable are accessed by the
`!attrs` attribute.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> z = g['level']  # Select a metadata variable
   >>> z.attrs  # Get the attributes
   {'CLASS': b'DIMENSION_SCALE',
    'NAME': b'netCDF dimension coordinate variable',
    '_Netcdf4Dimid': np.int32(0),
    'axis': 'Z',
    'level_type': 'pl',
    'long_name': 'pressure',
    'positive': 'down',
    'standard_name': 'air_pressure',
    'units': 'hPa'}
   >>> t = g['t']  # Select a data variable
   >>> t.attrs
   {'DIMENSION_LIST': (('level',), ('latitude',), ('longitude',)),
    '_FillValue': np.float64(9.969209968386869e+36),
    'coordinates': 'member forecast_reference_time step time',
    'long_name': 'Temperature',
    'param': 't',
    'paramId': 130,
    'standard_name': 'air_temperature',
    'units': 'kelvin'}

The attributes include ``CLASS``, ``NAME``, ``DIMENSION_SCALE``, and
``DIMENSION_LIST``, which are special HDF5 attributes required to
interpret the dataset as netCDF4 dataset.  See :ref:`Use-with-xnetcdf`
for a netCDF (as opposed to HDF5) view.

Variable dimensions
^^^^^^^^^^^^^^^^^^^

The dimensions of a data or metadata instance are accessed with the
`!dimensions` attribute

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')  # Open the dataset
   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
   >>> z = g['level']
   >>> z.dimensions
   ('level',)
   >>> t = g['t']
   >>> t.dimensions
   ('level', 'latitude', 'longitude')
