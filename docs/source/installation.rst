.. _Installation:

Installation
============

`grfive` requires Python 3.11 or later, and `numpy` (version 2.0.0 or
later). Reading GRIB datasets also needs `earthkit-data`, `pyproj`
(to describe projected grids with CF grid mappings), `cftime` (to
encode times in non-default calendars), `netCDF4` (to read ICON
horizontal grid files) and `fsspec` (to open remote datasets). All of
these are installed with `grfive`, which can be installed using
``pip`` with the command:

.. code-block:: console

    $ pip install grfive

A ``conda`` package is available from conda-forge:

.. code-block:: console

    $ conda install -c conda-forge grfive

The library can also be imported directly from the `grfive` source
root directory:

.. code-block:: console

    $ cd grfive
    $ pip install -e .
