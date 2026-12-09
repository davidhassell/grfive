"""UGRID mesh topology for GRIB data on unstructured (ICON) grids.

The GRIB messages only give the cell centres of an ICON grid (via
`earthkit`), not the cell vertices that CF needs to define the
cells. Those are in the ICON horizontal grid file that the GRIB's
``uuidOfHGrid`` identifies, and which the caller has to provide.

"""

from __future__ import annotations

import copy
import os

import numpy as np

from .grib_utils import _field_meta, _unique_name, _warn_user
from .netcdf_dataset import NetCDFDataset


def _normalise_uuid(uuid):
    """Return a UUID as lower-case hexadecimal digits.

    :Parameters:

        uuid: `str` or `bytes`
            A UUID, with or without hyphens.

    :Returns:

        `str`

    """
    if isinstance(uuid, bytes):
        uuid = uuid.decode()

    return str(uuid).replace("-", "").strip().lower()


def _check_icon_uuid(nc, path, uuid, warn=True):
    """Check an ICON grid file is the grid of the GRIB data.

    :Parameters:

        nc: `netCDF4.Dataset`
            The open ICON grid file.

        path: `str` or path-like
            The ICON grid file, for messages.

        uuid: `str` or `None`
            The GRIB ``uuidOfHGrid``.

        warn: `bool`, optional
            If False then don't warn if the check is not possible
            because a ``uuidOfHGrid`` is missing. A mismatch is
            always an error.

    :Returns:

        `None`

    """
    file_uuid = getattr(nc, "uuidOfHGrid", None)
    if uuid and file_uuid:
        if _normalise_uuid(uuid) != _normalise_uuid(file_uuid):
            raise ValueError(
                f"The ICON grid file {path!r} (uuidOfHGrid="
                f"{file_uuid}) is not the grid of the GRIB data "
                f"(uuidOfHGrid={uuid})"
            )
    elif warn:
        _warn_user(
            f"Can't check that the ICON grid file {path!r} is the "
            "grid of the GRIB data, because the uuidOfHGrid is "
            "missing from one of them"
        )


def _read_degrees(var):
    """Read a coordinate variable in degrees.

    :Parameters:

        var: `netCDF4.Variable`
            The variable, with its automatic scaling turned off.

    :Returns:

        `numpy.ndarray`

    """
    values = np.asarray(var[...], dtype="f8")
    if "rad" in str(getattr(var, "units", "radian")):
        values = np.rad2deg(values)

    return values


# For each place that ICON data can be: the grid file's dimension and
# the names of its longitude and latitude variables.
_ICON_LOCATIONS = {
    "cell": ("cell", "clon", "clat"),
    "vertex": ("vertex", "vlon", "vlat"),
    "edge": ("edge", "elon", "elat"),
}


def _icon_location(nc, npoints, path):
    """Find where on the ICON mesh the GRIB data are.

    The sizes of the cell, vertex and edge dimensions of an ICON grid
    file are different (for a triangular mesh, there are about twice as
    many cells as vertices and three times as many edges), so the
    number of GRIB data points identifies the location.

    :Parameters:

        nc: `netCDF4.Dataset`
            The open ICON grid file.

        npoints: `int`
            The number of horizontal points that the GRIB data have.

        path: `str` or path-like
            The ICON grid file, for messages.

    :Returns:

        `str` or `None`
            ``'cell'``, ``'vertex'`` or ``'edge'``, or `None` if no
            dimension of the grid file has *npoints* points.

    :Raises:

        `ValueError`
            If more than one location has *npoints* points.

    """
    matches = [
        location
        for location, (dim, _, _) in _ICON_LOCATIONS.items()
        if dim in nc.dimensions and nc.dimensions[dim].size == npoints
    ]
    if len(matches) > 1:
        raise ValueError(
            f"Can't tell where on the mesh the GRIB data are: the "
            f"{' and '.join(matches)} dimensions of the ICON grid file "
            f"{path!r} all have the same size as the data ({npoints})"
        )

    return matches[0] if matches else None


def _read_icon_centres(path, npoints, uuid, match=True, warn=True):
    """Read the horizontal coordinates of ICON data from a grid file.

    :Parameters:

        path: `str` or path-like
            The ICON grid file (netCDF).

        npoints: `int`
            The number of horizontal points that the GRIB data have.

        uuid: `str` or `None`
            The GRIB ``uuidOfHGrid``.

        match: `bool`, optional
            If False and no dimension of the grid file has the size
            of the data then return ``(None, None, None)``, instead
            of assuming that the data are on the cells.

        warn: `bool`, optional
            Passed to `_check_icon_uuid`.

    :Returns:

        `tuple`
            The location of the data on the mesh (``'cell'``,
            ``'vertex'`` or ``'edge'``), and the latitudes and
            longitudes in degrees of the points at that location.
            If *match* is True then the location is assumed to be
            ``'cell'`` if no dimension of the grid file has the size
            of the data.

    """
    import netCDF4

    with netCDF4.Dataset(os.fspath(path), "r") as nc:
        nc.set_auto_maskandscale(False)
        _check_icon_uuid(nc, path, uuid, warn=warn)

        location = _icon_location(nc, npoints, path)
        if location is None:
            if not match:
                return None, None, None

            location = "cell"

        _, lon_name, lat_name = _ICON_LOCATIONS[location]

        missing = [n for n in (lon_name, lat_name) if n not in nc.variables]
        if missing:
            raise ValueError(
                f"The ICON grid file {path!r} has no variable(s) {missing}"
            )

        lat = _read_degrees(nc[lat_name])
        lon = _read_degrees(nc[lon_name])

    if lat.shape != (npoints,) or lon.shape != (npoints,):
        raise ValueError(
            f"The ICON grid file {path!r} has {lat.size} {location}s, "
            f"but the GRIB data have {npoints}"
        )

    return location, lat, lon


def _icon_geography(lat, lon):
    """Make an earthkit geography from ICON cell centres.

    :Parameters:

        lat, lon: `numpy.ndarray`
            The cell centre latitudes and longitudes in degrees.

    :Returns:

        `earthkit.data.field.component.geography.GeographyBase`
            A geography whose grid type is ``'ICON'``, as for a grid
            that `earthkit` identifies itself.

    """
    from earthkit.data.field.component.geography import LatLonGeography

    class _IconGeography(LatLonGeography):
        def grid_type(self):
            return "ICON"

    return _IconGeography(lat, lon, shape=lat.shape)


def _earthkit_has_unstructured_grids():
    """Whether earthkit can get the centres of unstructured grids.

    :Returns:

        `bool`

    """
    try:
        from earthkit.data.utils.grid import ECKIT_GRID_SUPPORT
    except ImportError:
        return True

    return bool(
        ECKIT_GRID_SUPPORT.has_ecc_grid_spec and ECKIT_GRID_SUPPORT.has_grid
    )


def _with_icon_centres(ds, grid_file):
    """Give GRIB fields on an ICON grid their horizontal coordinates.

    `earthkit` finds the centres of an unstructured grid with eckit-geo,
    which not every ecCodes installation has, and only knows the cell
    centres. If an ICON grid file is provided then it is always used
    in preference to `earthkit`, and its coordinates for the cells,
    vertices or edges (as appropriate) become the geography of the
    fields. Otherwise *ds* is returned unchanged, unless the grid file
    has no cells, vertices or edges that match the data, in which case
    `earthkit`'s centres are kept if it has them.

    :Parameters:

        ds: `earthkit.data.FieldList`
            The fields.

        grid_file: `str`, path-like or `None`
            The ICON horizontal grid file.

    :Returns:

        `earthkit.data.FieldList`
            *ds* itself, or new fields with the file's coordinates as
            their geography.

    :Raises:

        `ValueError`
            If the centres are needed but there is no grid file.

    """
    if not len(ds) or _field_meta(ds[0], "gridType") != "unstructured_grid":
        return ds

    has_eckit = _earthkit_has_unstructured_grids()
    uuid = _field_meta(ds[0], "uuidOfHGrid")
    if grid_file is None:
        if has_eckit:
            return ds

        raise ValueError(
            "earthkit can't find the cell centres of the GRIB data's "
            "unstructured grid, because eckit-geo support is not "
            "available in ecCodes. Only ICON grids are currently "
            "supported without it: for an ICON grid, set the "
            "'icon_grid_file' mapping option to the ICON horizontal "
            f"grid file (uuidOfHGrid={uuid}), from which the cell "
            "centres can be read."
        )

    npoints = _field_meta(ds[0], "numberOfDataPoints")

    # The mesh is added later, and that checks the uuid again
    # (warning if it can't), so don't warn about it twice
    location, lat, lon = _read_icon_centres(
        grid_file, npoints, uuid, match=not has_eckit, warn=False
    )
    if location is None:
        # The file doesn't match the data, so keep earthkit's centres
        # (the mesh will then be incomplete, with a warning)
        return ds

    if location in ("vertex", "edge"):
        _warn_user(
            f"The GRIB data are on the {location}s of the ICON grid, "
            f"not the cells, and the {location} coordinates are read "
            f"from the ICON grid file {grid_file!r}"
        )

    import earthkit.data as ekd

    from earthkit.data.field.handler.geography import (
        GeographyFieldComponentHandler,
    )

    geography = GeographyFieldComponentHandler.from_component(
        _icon_geography(lat, lon)
    )

    # Field.set(geography=...) would drop the fields' GRIB metadata,
    # so instead copy each field and swap only its geography.
    fields = []
    for field in ds:
        field = copy.copy(field)
        field._components = {**field._components, "geography": geography}
        fields.append(field)

    return ekd.FieldList.from_fields(fields)


def _read_icon_grid_file(path, npoints, uuid):
    """Read the mesh of an ICON horizontal grid file.

    :Parameters:

        path: `str` or path-like
            The ICON grid file (netCDF).

        npoints: `int`
            The number of horizontal points that the GRIB data have.

        uuid: `str` or `None`
            The GRIB ``uuidOfHGrid``, which is checked against the
            file's attribute of the same name when both are known.

    :Returns:

        `dict`
            With keys ``'location'`` (where the data are on the mesh:
            ``'cell'``, ``'vertex'`` or ``'edge'``; assumed to be
            ``'cell'`` if no dimension of the grid file has the size
            of the data), ``'lon'`` and ``'lat'`` (the node longitudes
            and latitudes in degrees), ``'connectivity'`` and
            ``'uuid'`` (the file's ``uuidOfHGrid``, or `None`). The
            connectivity is the ``(n, nv)`` array of 1-based node
            indices of each cell (for cell or vertex data) or edge
            (for edge data), or `None`, with a warning, if it is
            unusable.

    """
    import netCDF4

    with netCDF4.Dataset(os.fspath(path), "r") as nc:
        nc.set_auto_maskandscale(False)

        _check_icon_uuid(nc, path, uuid)
        location = _icon_location(nc, npoints, path) or "cell"

        needed = ["vlon", "vlat"]
        if location == "cell":
            needed.append("vertex_of_cell")
        elif location == "edge":
            needed.append("edge_vertices")

        missing = [n for n in needed if n not in nc.variables]
        if missing:
            raise ValueError(
                f"The ICON grid file {path!r} has no variable(s) {missing}"
            )

        # ICON stores the vertices of each cell as (nv, cell), and of
        # each edge as (2, edge)
        connectivity = None
        name = "edge_vertices" if location == "edge" else "vertex_of_cell"
        if name in nc.variables:
            connectivity = np.ascontiguousarray(nc[name][...].T)

        lon, lat = (_read_degrees(nc[n]) for n in ("vlon", "vlat"))
        file_uuid = getattr(nc, "uuidOfHGrid", None)

    problem = None
    if connectivity is not None:
        if location == "cell" and connectivity.shape[0] != npoints:
            problem = (
                f"has {connectivity.shape[0]} cells, but the GRIB data "
                f"have {npoints}"
            )
        elif connectivity.size and (
            connectivity.min() < 1 or connectivity.max() > lon.size
        ):
            problem = (
                "has cell vertex indices outside the range of its vertices"
            )

    if problem:
        _warn_user(
            f"The ICON grid file {path!r} {problem}, so the mesh "
            "connectivity is omitted. The horizontal coordinates are "
            "unaffected."
        )
        connectivity = None
    elif connectivity is not None:
        connectivity = connectivity.astype("i4")

    return {
        "location": location,
        "lon": lon,
        "lat": lat,
        "connectivity": connectivity,
        "uuid": file_uuid,
    }


def _warn_no_grid_file(uuid):
    """Warn that the mesh topology can't be made.

    :Parameters:

        uuid: `str`
            The ``uuidOfHGrid`` of the GRIB data, which identifies the
            ICON horizontal grid file that is needed.

    :Returns:

        `None`

    """
    _warn_user(
        "The GRIB data are on an unstructured ICON grid, for which only "
        "the cell centre latitudes and longitudes are available. The "
        "cell bounds and connectivity (a UGRID mesh topology) are "
        "not, so operations that need them, such as area weighting, "
        "are not possible. To create them when opening the GRIB "
        "dataset, set the 'icon_grid_file' key of the "
        "'cf_mapping' option to the "
        f"ICON horizontal grid file (uuidOfHGrid={uuid})."
    )


def _apply_icon_mesh(spec, field, grid_file):
    """Add a UGRID mesh topology for data on an ICON grid.

    Where the data are on the mesh (the cells, vertices or edges) is
    found from the number of data points, by comparing it with the
    sizes of the dimensions of the ICON grid file. A ``mesh`` topology
    variable is created, with the mesh node coordinates and the
    connectivity read from the grid file (the connectivity is omitted,
    with a warning, if it doesn't match the data), and with the grid
    file's name and ``uuidOfHGrid`` as provenance attributes. Each
    variable on the grid gets ``mesh`` and ``location`` attributes
    (``"face"``, ``"node"`` or ``"edge"``). The latitudes and
    longitudes of the data are kept as the coordinates of that
    location.

    If no grid file is given then a warning is issued and *spec* is
    returned unchanged.

    :Parameters:

        spec: `NetCDFDataset`
            The dataset.

        field: `earthkit.data.Field`
            A GRIB field on the ICON grid.

        grid_file: `str`, path-like or `None`
            The ICON horizontal grid file.

    :Returns:

        `NetCDFDataset`
            A new dataset with the mesh, or *spec* itself if there is
            no grid file or the grid has no single horizontal
            dimension.

    """
    uuid = _field_meta(field, "uuidOfHGrid")
    if grid_file is None:
        _warn_no_grid_file(uuid)
        return spec

    lat_dims = spec.aux_vars.get("latitude", ((),))[0]
    if len(lat_dims) != 1:
        return spec

    (hdim,) = lat_dims
    grid = _read_icon_grid_file(grid_file, spec.dimensions[hdim], uuid)
    location, lon, lat = grid["location"], grid["lon"], grid["lat"]
    connectivity = grid["connectivity"]

    used = {*spec.coord_vars, *spec.aux_vars, *spec.data_vars}
    mesh = _unique_name("mesh", used)
    kind = "edge" if location == "edge" else "face"
    conn_name = _unique_name(f"{mesh}_{kind}_nodes", used)
    nv_dim = _unique_name(f"{mesh}_nv", set(spec.dimensions))

    dimensions = dict(spec.dimensions)
    aux_vars = dict(spec.aux_vars)
    aux_vars[mesh] = None  # Keep the mesh variable first
    mesh_attrs = {
        "cf_role": "mesh_topology",
        "long_name": "Topology of the ICON triangular mesh",
        "topology_dimension": 1 if location == "edge" else 2,
    }

    if location == "vertex":
        # The data are on the nodes, so their coordinates are the nodes'
        mesh_attrs["node_coordinates"] = "longitude latitude"
        # The faces are the cells of the grid file
        conn_dim = _unique_name(f"{mesh}_face", set(spec.dimensions))
        if connectivity is not None:
            dimensions[conn_dim] = connectivity.shape[0]
    else:
        node_dim = _unique_name(f"{mesh}_node", set(spec.dimensions))
        node_x = _unique_name(f"{mesh}_node_x", used)
        node_y = _unique_name(f"{mesh}_node_y", used)
        dimensions[node_dim] = lon.size
        mesh_attrs["node_coordinates"] = f"{node_x} {node_y}"
        mesh_attrs[f"{kind}_coordinates"] = "longitude latitude"
        conn_dim = hdim
        aux_vars[node_x] = (
            (node_dim,),
            lon,
            {
                "standard_name": "longitude",
                "long_name": "longitude of mesh nodes",
                "units": "degrees_east",
            },
        )
        aux_vars[node_y] = (
            (node_dim,),
            lat,
            {
                "standard_name": "latitude",
                "long_name": "latitude of mesh nodes",
                "units": "degrees_north",
            },
        )

    if connectivity is not None:
        dimensions[nv_dim] = connectivity.shape[1]
        mesh_attrs[f"{kind}_node_connectivity"] = conn_name
        mesh_attrs[f"{kind}_dimension"] = conn_dim
        aux_vars[conn_name] = (
            (conn_dim, nv_dim),
            connectivity,
            {
                "cf_role": f"{kind}_node_connectivity",
                "long_name": f"Maps each {kind} to its nodes",
                "start_index": 1,
            },
        )

    mesh_attrs["grid_file"] = os.path.basename(os.fspath(grid_file))
    uuid_attr = grid["uuid"] or uuid
    if uuid_attr:
        mesh_attrs["uuidOfHGrid"] = str(uuid_attr)

    aux_vars[mesh] = ((), np.array(0, dtype="i4"), mesh_attrs)

    mesh_location = {"cell": "face", "vertex": "node", "edge": "edge"}[
        location
    ]
    data_vars = {}
    for name, (dims, data, attrs) in spec.data_vars.items():
        if hdim in dims:
            attrs = {**attrs, "mesh": mesh, "location": mesh_location}

        data_vars[name] = (dims, data, attrs)

    return NetCDFDataset(
        dimensions=dimensions,
        coord_vars=spec.coord_vars,
        data_vars=data_vars,
        aux_vars=aux_vars,
        global_attrs=spec.global_attrs,
    )
