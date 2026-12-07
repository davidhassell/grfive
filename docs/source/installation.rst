.. _Installation:

Installation
============

`grfive` requires Python 3.11 or later, and `numpy` (version 2.0.0 or
later). Reading GRIB datasets also needs `earthkit-data`, `pyproj` (to
describe projected grids with CF grid mappings), `cftime` (to encode
times in non-default calendars), `netCDF4` (to read ICON horizontal
grid files) and `fsspec` (to open remote datasets). All of these are
installed with `grfive`, which can be installed using ``pip`` with the
command:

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

Optional dependencies
---------------------

The `eckit` package, together with an ecCodes that is built with
eckit-geo support, lets `earthkit-data` look up the cell centres of
unstructured grids (such as ICON) from the ``uuidOfHGrid`` in the GRIB
message. Without them, the cell centres of an ICON grid are read from
the ICON horizontal grid file instead, which is then required (see
:ref:`ICON-grids`). Nothing else needs them.
