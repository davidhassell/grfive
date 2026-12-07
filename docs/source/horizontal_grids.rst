.. _Horizontal-grids:

Horizontal grids
================

The horizontal coordinates, and the grid mapping variable that
describes them, are in nearly all cases found from the GRIB metadata
without any help from the user. This includes regular and rotated
latitude-longitude, Gaussian, Lambert conformal, Lambert azimuthal
equal area, polar stereographic, Mercator, and HEALPix grids. The
structure of the resulting `grfive.File` is described in
:ref:`CF-netCDF-structure`.

There are some special cases, described on this page:

* :ref:`ICON grids <ICON-grids>`, for which the cell vertices and
  connectivity need an extra file.

* :ref:`Other grids <Other-grids>`, with only the cell centre
  latitudes and longitudes, or only a description of the grid that
  CF can not yet express.

.. _ICON-grids:

ICON grids
----------

A GRIB message on an unstructured grid does not contain the cell
centres, only the identifier of the grid (``uuidOfHGrid``).
`earthkit` can find the centre latitudes and longitudes of the
ICON-DWD, ICON-CH, ICON-MPIM grids by looking up that identifier in
its registry of grids, and downloading the grid's mesh topology from
ECMWF the first time that they are needed. Only ICON is currently
supported by `grfive`. The registry has the cell centres only: the
cell vertices, which a UGRID mesh topology needs, are only in the ICON
horizontal grid file for that ``uuidOfHGrid``, which has to be
provided with the ``icon_grid_file`` mapping option:

.. code-block:: python

   >>> g = grfive.File(
   ...     "icon.grib2",
   ...     mapping={"icon_grid_file": "icon_grid_0026_R03B07_G.nc"},
   ... )

The GRIB message does not say where on the mesh the data are, so
that is found by comparing the number of data points with the sizes
of the cell, vertex and edge dimensions of the grid file (which are
different for a triangular mesh). If they are not all different, and
more than one matches the data, then an error is raised. If none
match, the data are assumed to be on the cells.

When the grid file is provided, the result follows the `CF UGRID
conventions
<https://cfconventions.org/cf-conventions/cf-conventions.html#ugrid-conventions>`_
for unstructured meshes, so that tools that understand UGRID can use
the cells, edges and nodes of the mesh. In particular, the data have
``mesh`` and ``location`` attributes, and a ``mesh`` topology variable
(with ``cf_role="mesh_topology"``) defines the nodes and the
connectivity:

* Cell data have ``location="face"``, and the mesh has the face to
  node connectivity.

* Edge data have ``location="edge"``, and the mesh has the edge to
  node connectivity.

* Vertex data have ``location="node"``, and the mesh has the face to
  node connectivity of the grid's cells.

Data on vertices or edges are unusual. A warning is issued, and their
coordinates are read from the grid file, because `earthkit` only knows
the cell centres.

The ``mesh`` variable also has ``grid_file`` and
``uuidOfHGrid`` attributes that record the grid file that the mesh
came from. The grid file is checked against the GRIB's
``uuidOfHGrid``. If the grid file does not have the same number of
cells as the GRIB data, or its cell vertex indices are out of range,
then a warning is issued and the connectivity is omitted, but the cell
centres and mesh nodes are kept.

A grid file that is provided is always used in preference to the
centres that `earthkit` looks up, so the coordinates come from the
grid file. `earthkit` needs an ecCodes built with eckit-geo support
(and the ``eckit`` package) to look up the centres. If that is not
available, then the grid file is required.

Without the grid file a warning is issued, and the data have only the
cell centre latitudes and longitudes. That is enough for many
purposes, such as taking a maximum, but not for anything that needs
the cells or their neighbours, such as area weighting. The
connectivity is not guessed.

.. _Other-grids:

Other grids
-----------

* Unstructured grids other than ICON (such as FESOM), and ORCA
  tripolar grids, get the cell centre latitudes and longitudes that
  `earthkit` finds, but no mesh topology. `earthkit` also provides
  mesh connectivity for FESOM grids, but this is not used.

* The reduced Gaussian structure of the grid is not described, because
  it awaits CF-1.14. Reduced Gaussian data have only the latitudes and
  longitudes that `earthkit` computes, on a single ``values``
  dimension. Rotated reduced Gaussian data also get a
  ``rotated_latitude_longitude`` grid mapping, which records the
  rotation but not the Gaussian structure (CF has no combined grid
  mapping, yet).
