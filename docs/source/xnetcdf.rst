.. _Use-with-xnetcdf:

Use with `xnetcdf`
==================

A netCDF (as opposed to HDF5) view of the dataset, that more clearly
defines the dimensions, is easily found via the `xnetcdf
<https://xnetcdf.readthedocs.io>`_ library, a Python library for
representing datasets with a common netCDF view.

If `xnetcdf` is passed the name of a GRIB dataset then it will itself
use `grfive` internally to open the dataset. The access to the data
arrays is lazy.

The examples in this section use the `tuv_pl.grib` dataset (`download
<https://raw.githubusercontent.com/davidhassell/grfive/main/tests/data/tuv_pl.grib>`_).

.. code-block:: python
   :caption: Create a `xnetcdf.Dataset` instance directly from the
             file.

   >>> import xnetcdf
   >>> x = xnetcdf.Dataset('tuv_pl.grib')  # Pass the dataset name to xnetcdf
   >>> x
   tuv_pl.grib: <xnetcdf.Dataset: /, 4 dimensions, 12 variables, 0 groups>
   >>> print(x)
   tuv_pl.grib: <xnetcdf.Dataset: /, 4 dimensions, 12 variables, 0 groups>
       Dimensions:
           level: <xnetcdf.Dimension: /level, size=6>
           latitude: <xnetcdf.Dimension: /latitude, size=7>
           longitude: <xnetcdf.Dimension: /longitude, size=12>
           bnds: <xnetcdf.Dimension: /bnds, size=2>
       Variables:
           level: <xnetcdf.Variable: /level, shape=(6,), dimensions=(/level,)>
           latitude: <xnetcdf.Variable: /latitude, shape=(7,), dimensions=(/latitude,)>
           longitude: <xnetcdf.Variable: /longitude, shape=(12,), dimensions=(/longitude,)>
           member: <xnetcdf.Variable: /member, shape=(), dimensions=()>
           forecast_reference_time: <xnetcdf.Variable: /forecast_reference_time, shape=(), dimensions=()>
           step: <xnetcdf.Variable: /step, shape=(), dimensions=()>
           time: <xnetcdf.Variable: /time, shape=(), dimensions=()>
           latitude_bnds: <xnetcdf.Variable: /latitude_bnds, shape=(7, 2), dimensions=(/latitude, /bnds)>
           longitude_bnds: <xnetcdf.Variable: /longitude_bnds, shape=(12, 2), dimensions=(/longitude, /bnds)>
           t: <xnetcdf.Variable: /t, shape=(6, 7, 12), dimensions=(/level, /latitude, /longitude)>
           u: <xnetcdf.Variable: /u, shape=(6, 7, 12), dimensions=(/level, /latitude, /longitude)>
           v: <xnetcdf.Variable: /v, shape=(6, 7, 12), dimensions=(/level, /latitude, /longitude)>

The `grfive.File` options can be set with the *earthkit_options*
keyword of `xnetcdf.Dataset`, so that, for instance, the calendar of
the time coordinates can be changed. See the `xnetcdf` documentation
for details.

.. code-block:: python
   :caption: Set a `grfive.File` option.

   >>> x = xnetcdf.Dataset(
   ...     'tuv_pl.grib',
   ...     earthkit_options={'mapping': {'calendar': '365_day'}},
   ... )

.. code-block:: python
   :caption: Display the `xnetcdf.Dataset.ncdump` description of the
             dataset (shortened).

   >>> x.ncdump()
   netcdf tuv_pl.grib {
   dimensions:
        level = 6 ;
        latitude = 7 ;
        longitude = 12 ;
        bnds = 2 ;
   variables:
        int64 level(level) ;
            level:axis = "Z" ;
            level:level_type = "pl" ;
            level:long_name = "pressure" ;
            level:positive = "down" ;
            level:standard_name = "air_pressure" ;
            level:units = "hPa" ;
        double latitude(latitude) ;
            latitude:axis = "Y" ;
            latitude:bounds = "latitude_bnds" ;
            latitude:long_name = "latitude" ;
            latitude:standard_name = "latitude" ;
            latitude:units = "degrees_north" ;
        ...
        double t(level, latitude, longitude) ;
            t:_FillValue = 9.969209968386869e+36 ;
            t:coordinates = "member forecast_reference_time step time" ;
            t:long_name = "Temperature" ;
            t:param = "t" ;
            t:paramId = 130LL ;
            t:standard_name = "air_temperature" ;
            t:units = "kelvin" ;
        ...

   // global attributes:
            :Conventions = "CF-1.13" ;
            :class = "od" ;
            :date = 20180801LL ;
            :domain = "g" ;
            :expver = "0001" ;
            :institution = "ECMWF" ;
            :number = 0LL ;
            :stream = "oper" ;
            :time = 1200LL ;
            :type = "an" ;
   }
