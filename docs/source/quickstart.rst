.. _Quick-start:

Quick start
===========

The examples in this section use the `tuv_pl.grib` dataset (`download
<https://raw.githubusercontent.com/NCAS-CMS/grfive/main/tests/data/tuv_pl.grib>`_).

----

Using `grfive` to open a dataset and inspect its contents:

.. code-block:: python
   :caption: Example

    import grfive

    # Open the dataset, which reads only its metadata
    with grfive.File('tuv_pl.grib') as g:
        # A one-line summary of the dataset
        print(repr(g))

        # A longer summary of the dataset
        print(g)

        # Use the dump() method for an even more detailed view
        f.dump()

        # Use the dump() method with "data=True" for yet more detail
        f.dump(data=True)

        # Access a variable
        t = g['t']

        # A one-line summary of the variable
        print(repr(t))

        # Print the variable attributes
        print(t.attrs)

        # Print the data array from the variable
        print(t[...])

----

.. rubric:: Import the library and open the dataset.

See `grfive.File`.

.. code-block:: python
   :caption: Example

   >>> import grfive
   >>> g = grfive.File('tuv_pl.grib')

.. rubric:: Display the `repr` description of the dataset

This one-line description includes the dataset name, and how many data
variables and metadata variables there are.

.. code-block:: python
   :caption: Example

   >>> g
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>

.. rubric:: Display the `str` description of the dataset

In addition to the `repr` output, this shows some details about each
data and metadata variable. The `grfive.DataVariable` and
`grfive.Variable` descriptions indicate which dimensions are spanned
by their data arrays.

.. code-block:: python
   :caption: Example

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

.. rubric:: Display the `~grfive.File.dump` description of the dataset

In addition to the `str` description, this shows the attributes of the
dataset and of each data and metadata variable. If the ``data=True``
keyword is used, then each variable's data array is also displayed.

.. code-block:: python
   :caption: Example

   >>> g.dump()
   tuv_pl.grib: <grfive.File: 3 data variables, 10 metadata variables>
       Attributes:
           class: 'od'
           stream: 'oper'
           type: 'an'
           expver: '0001'
           date: 20180801
           time: 1200
           domain: 'g'
           number: 0
           Conventions: 'CF-1.13'
           institution: 'ECMWF'
       Data variables:
           t: <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
               Attributes:
                   DIMENSION_LIST: (('level',), ('latitude',), ('longitude',))
                   _FillValue: np.float64(9.969209968386869e+36)
                   coordinates: 'member forecast_reference_time step time'
                   long_name: 'Temperature'
                   param: 't'
                   paramId: 130
                   standard_name: 'air_temperature'
                   units: 'kelvin'
           u: <grfive.DataVariable: u, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
               ...
       Metadata variables:
           level: <grfive.DimensionScale: level, shape=(6,)>
               Attributes:
                   CLASS: b'DIMENSION_SCALE'
                   NAME: b'netCDF dimension coordinate variable'
                   _Netcdf4Dimid: np.int32(0)
                   axis: 'Z'
                   level_type: 'pl'
                   long_name: 'pressure'
                   positive: 'down'
                   standard_name: 'air_pressure'
                   units: 'hPa'
           ...

(The output has been shortened here.)

.. rubric:: Access a variable and read its data

Variables are accessed by name, as for a dictionary. Their data are
only read from disk when they are indexed.

.. code-block:: python
   :caption: Example

   >>> t = g['t']
   >>> t
   <grfive.DataVariable: t, shape=(6, 7, 12), dimensions=(level, latitude, longitude)>
   >>> t.attrs['standard_name']
   'air_temperature'
   >>> t[0, :2, :3]
   array([[272.56417847, 272.56417847, 272.56417847],
          [288.56417847, 296.56417847, 288.56417847]])
   >>> g['level'][...]
   array([1000,  850,  700,  500,  400,  300])

----

Options for the conversion to CF, such as the calendar of the time
coordinates, are given when the dataset is opened:

.. code-block:: python
   :caption: Example

    import grfive

    g = grfive.File(
        'tuv_pl.grib',
        mapping={'calendar': '365_day', 'derive_bounds': False},
    )

See `grfive.File` for all of the options, and :ref:`CF-metadata` for
the details of the conversion.

----

The dataset can also be given as an `earthkit.data.FieldList`, which
allows `earthkit.data` to read and select from any of its sources:

.. code-block:: python
   :caption: Example

    import earthkit.data as ekd
    import grfive

    fieldlist = ekd.from_source('file', 'tuv_pl.grib').to_fieldlist()
    g = grfive.File(fieldlist)
