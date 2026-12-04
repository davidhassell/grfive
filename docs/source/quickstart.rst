.. _Quick-start:

Quick start
===========

The examples in this section use the `tuv_pl.grib` dataset (`download
<https://raw.githubusercontent.com/davidhassell/grfive/main/tests/data/tuv_pl.grib>`_).

----

Using `grfive` to open a dataset and inspect its contents:

.. code-block:: python
   :caption: Example

    import grfive

    # Open the dataset, which reads only its metadata
    with grfive.File('tuv_pl.grib') as f:
        # The names of the variables, and the dataset attributes
        print(list(f))
        print(f.attrs)

        # A data variable, and its dimensions and attributes
        t = f['t']
        print(t.shape, t.dimensions)
        print(t.attrs)

        # Read the data, or just a part of it
        everything = t[...]
        one_level = t[0]

        # A coordinate variable, which has a CF standard name and units
        level = f['level']
        print(level[...], level.attrs['standard_name'], level.attrs['units'])

----

Options for the conversion to CF, such as the calendar of the time
coordinates, are given when the dataset is opened:

.. code-block:: python
   :caption: Example

    import grfive

    f = grfive.File(
        'tuv_pl.grib',
        mapping={'calendar': '365_day', 'derive_bounds': False},
    )

See `grfive.File` for all of the options, and :ref:`GRIB` for the
details of the conversion.

----

The dataset can also be given as an `earthkit.data` field list, which
allows `earthkit.data` to read and select from any of its sources:

.. code-block:: python
   :caption: Example

    import earthkit.data as ekd
    import grfive

    fieldlist = ekd.from_source('file', 'tuv_pl.grib').to_fieldlist()
    f = grfive.File(fieldlist)
