"""Make the small ICON test data in ``tests/data`` from real ICON files.

Run it once, to (re)create the test data::

    python scripts/make_icon_test_data.py ICON_GRID.nc ICON_DATA.grib2

where ``ICON_GRID.nc`` is a real ICON horizontal grid file and
``ICON_DATA.grib2`` is a GRIB2 file on that grid. It writes:

* ``icon_patch_grid.nc``: the part of the grid file that is a small
  patch of cells, with the vertices and edges that they use, renumbered
  from 1. The ``uuidOfHGrid`` is unchanged.

* ``icon_patch_cell.grib2``, ``icon_patch_vertex.grib2``,
  ``icon_patch_edge.grib2``: one message each, copied from the first
  message of the GRIB file but with dummy data (``0, 1, 2, ...``) on
  the cells, vertices or edges of the patch.

The number of cells, vertices and edges of the patch are all different,
as they are in any real ICON grid, so that the location of the data on
the mesh can be found from their size.

"""

import argparse
import os

import eccodes
import netCDF4
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, os.pardir, "tests", "data")

# Cells to grow the patch from, and the number of rings of neighbouring
# cells to add
SEED_CELL = 1000
RINGS = 2

# Variables that are kept, by the dimension that they are subset along
COORDS = {
    "cell": ("clon", "clat"),
    "vertex": ("vlon", "vlat"),
    "edge": ("elon", "elat"),
}


def patch_cells(nc):
    """Return the 0-based indices of a connected patch of cells."""
    vertex_of_cell = nc["vertex_of_cell"][...].T - 1
    cells = {SEED_CELL}
    for _ in range(RINGS):
        vertices = np.unique(vertex_of_cell[sorted(cells)])
        touching = np.isin(vertex_of_cell, vertices).any(axis=1)
        cells |= set(np.flatnonzero(touching))

    return np.array(sorted(cells))


def renumber(indices, parents):
    """Map 1-based *parents* values to 1-based positions in *indices*."""
    lookup = np.zeros(parents.max() + 1, dtype="i4")
    lookup[indices + 1] = np.arange(1, indices.size + 1)
    return lookup[parents]


def write_grid(nc, cells, path):
    """Write the grid file for the patch, and return the sizes."""
    vertex_of_cell = nc["vertex_of_cell"][...][:, cells]
    edge_of_cell = nc["edge_of_cell"][...][:, cells]
    vertices = np.unique(vertex_of_cell) - 1
    edges = np.unique(edge_of_cell) - 1
    edge_vertices = nc["edge_vertices"][...][:, edges]

    sizes = {"cell": cells.size, "vertex": vertices.size, "edge": edges.size}
    if len(set(sizes.values())) != 3:
        raise ValueError(f"Patch sizes are not all different: {sizes}")

    with netCDF4.Dataset(path, "w") as out:
        out.title = "Small patch of an ICON grid, for tests"
        out.uuidOfHGrid = nc.uuidOfHGrid
        for name, size in sizes.items():
            out.createDimension(name, size)

        out.createDimension("nv", 3)
        out.createDimension("nc", 2)
        for dim, names in COORDS.items():
            index = {"cell": cells, "vertex": vertices, "edge": edges}[dim]
            for name in names:
                var = out.createVariable(name, "f8", (dim,))
                var.units = "radian"
                var[:] = nc[name][...][index]

        var = out.createVariable("vertex_of_cell", "i4", ("nv", "cell"))
        var[:] = renumber(vertices, vertex_of_cell)
        var = out.createVariable("edge_vertices", "i4", ("nc", "edge"))
        var[:] = renumber(vertices, edge_vertices)

    return sizes


def write_grib(source, sizes):
    """Write a dummy-data GRIB2 file for each location."""
    with open(source, "rb") as f:
        message = eccodes.codes_grib_new_from_file(f)

    for location, size in sizes.items():
        handle = eccodes.codes_clone(message)
        eccodes.codes_set(handle, "packingType", "grid_simple")
        eccodes.codes_set(handle, "numberOfDataPoints", size)
        eccodes.codes_set_values(handle, np.arange(size, dtype="f8"))
        path = os.path.join(DATA, f"icon_patch_{location}.grib2")
        with open(path, "wb") as f:
            eccodes.codes_write(handle, f)

        eccodes.codes_release(handle)

    eccodes.codes_release(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("grid_file", help="a real ICON grid file")
    parser.add_argument("grib_file", help="GRIB2 data on that grid")
    args = parser.parse_args()

    with netCDF4.Dataset(args.grid_file) as nc:
        nc.set_auto_maskandscale(False)
        sizes = write_grid(
            nc, patch_cells(nc), os.path.join(DATA, "icon_patch_grid.nc")
        )

    write_grib(args.grib_file, sizes)
    print(f"Wrote ICON test data for a patch with {sizes}")


if __name__ == "__main__":
    main()
