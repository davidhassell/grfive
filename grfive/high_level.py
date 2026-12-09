"""The `File` class, a `pyfive`-like view of a GRIB file."""

from collections.abc import Mapping
import os

import numpy as np

from .grib_to_netcdf import grib_to_netcdf_dataset
from .variable import DataVariable, DimensionScale, Variable


class File(Mapping):
    """Read a GRIB file.

    The fields of the file are combined, where possible, into
    variables with N-d data, and described with CF metadata. See
    `grib_to_netcdf_dataset` for the details of how.

    :CF mappings:

    The contents of the dataset are mapped to CF dimensions and
    coordinate variables (as `DimensionScale` objects); auxiliary
    coordinate, domain ancillary, bounds and grid mapping variables
    (as `Variable` objects); and data variables (as `DataVariable`
    objects).

    :Performance:

    The read of the dataset is lazy in that only the metadata are read
    during the initial read. A data array in the dataset is then read
    on demand, and then only the fields needed for the part of the
    data array requested by the indexing.

    :Interoperability:

    This class follows the `pyfive.File` API.

    :Parameters:

        filename:
            The GRIB dataset to be read. One of a local path or
            ``file://`` URI, an ``http(s)://`` or ``ftp://`` URL, an
            ``fsspec`` URI or ``OpenFile`` object, raw bytes, an open
            binary stream, an `earthkit.data.FieldList` or ``Source``,
            or a sequence of ``Field`` objects.

        mode: `str`
            The data access mode. Only ``'r'`` (read-only) is allowed.

        cf_mapping: `dict` or `None`, optional
            Options for the mapping to CF. Valid keys are:

            * ``'calendar'``: `str`

              The CF calendar name used when encoding datetime
              coordinates into numeric ``'<unit> since YYYY-01-01'``
              values. Non-default calendars use `cftime` for
              conversion. By default ``'proleptic_gregorian'`` is
              assumed.

            * ``'decreasing_atmos_pressure'``: `bool`

              If True (the default) then 1-d atmospheric pressure
              coordinates that are strictly increasing (e.g. ``300 ->
              1000`` hPa) are reversed to decreasing order
              (surface-to-top, ``1000 -> 300`` hPa), and all variables
              sharing that dimension are flipped lazily along the
              corresponding axis.

            * ``'squeeze'``: `bool` or `None`

              If True (the default) then drop size 1, non-horizontal
              dimensions (such as ``forecast_reference_time``,
              ``step``, ``level`` or ``member``) from the data
              variables' data arrays, and keep their coordinates as
              scalars. If False then keep them in the data arrays. If
              `None`, resolves to False for the ``'earthkit'`` profile
              and True otherwise.

            * ``'derive_bounds'``: `bool`

              If True (the default) then cell bounds are derived for
              equally spaced 1-d horizontal coordinates (including
              projection and rotated-pole coordinates), as the
              mid-points between neighbouring points. GRIB defines
              grid points, not cells, so these bounds are an
              assumption. If False then no such bounds are
              created. Time and vertical bounds are described by the
              GRIB metadata, and are not affected.

            * ``'icon_grid_file'``: `str` or path-like

              For data on an unstructured ICON grid, the ICON
              horizontal grid file (netCDF) that has the same
              ``uuidOfHGrid`` as the GRIB. The GRIB only gives the
              cell centres, so the file is needed to create the UGRID
              mesh topology (node coordinates and face to node
              connectivity), which defines the cells. If it is not
              given then a warning is issued, and only the cell centre
              latitudes and longitudes are created. It is ignored for
              other grids.

            Setting to *cf_mapping* to `None` (the default) is
            equivalent to providing an empty dictionary.

        from_source_options: `dict`, optional
            Options for `earthkit.data.from_source`. The special key
            ``'name'`` is its first positional argument, the source
            type (such as ``'file'`` or ``'stream'``), which bypasses
            automatic input type detection. All other keys are passed
            as keyword arguments. Setting to `None` (the default) is
            equivalent to providing an empty dictionary.

        profile_options: `dict` or `str` or `Profile`, optional
            Options for the `earthkit.data` profile. The special key
            ``'name'`` is the profile name or object (e.g.
            ``'auto'``, ``'grib'``, ``'mars'``, or ``'earthkit'``)
            that decides which GRIB keys become dimensions. When
            ``'auto'`` (the default), selects ``'mars'`` if MARS keys
            (``mars.class`` or ``levtype``) can be read from the first
            field, which is almost always the case, even for files not
            made with MARS, and ``'grib'`` otherwise. All other keys
            are passed as keyword arguments to the profile, such as
            ``allow_holes=True``,
            ``rename_dims=...``, ``extra_dims=...`` or
            ``add_earthkit_attrs=True`` (which defaults to False
            here). ``'squeeze'`` can't be set here, but in
            *cf_mapping*. A profile name or object may be given
            instead of a dictionary, as shorthand for ``{'name':
            profile_options}``, e.g. ``'grib'`` is equivalent to
            ``{'name': 'grib'}``. Setting to `None` (the default) is
            equivalent to providing an empty dictionary.

        verbose: `int`, optional
            Set the verbosity. If *verbose* is ``0`` there is no
            verbose output, and more output is produced for
            progressively larger values of *verbose*. Values of ``5``
            and higher (or the value ``-1``) produce the same
            maximally verbose output.

    """

    def __init__(
        self,
        filename,
        mode="r",
        cf_mapping=None,
        from_source_options=None,
        profile_options=None,
        verbose=0,
    ):
        if mode != "r":
            raise ValueError(
                f"{self.__class__.__name__} only supports read-only mode='r'"
            )

        # Strings are kept as they are, since converting a URL to a
        # `Path` would mangle it (e.g. "https://x/y" -> "https:/x/y")
        if isinstance(filename, (str, os.PathLike)):
            self.filename = str(os.fspath(filename))
        else:
            self.filename = str(getattr(filename, "path", "<file-like>"))

        options = {
            "cf_mapping": cf_mapping,
            "from_source_options": from_source_options,
            "profile_options": profile_options,
        }
        self.options = options

        d = grib_to_netcdf_dataset(filename, **options)

        self.mode = mode
        self.parent = None
        self.name = "/"
        self.path = "/"

        # Initialise the _Netcdf4Dimid attribute of DimensionScale
        # instances. This list get updated in-place during each
        # DimensionScale initialisation.
        Netcdf4Dimid = [np.int32(0)]

        # Initialise the dictionary of all (i.e. data and metadata)
        # variables, keyed by their variable names.
        all_variables = {}

        # Initialise the list of data variable names
        data_variable_names = []

        self.attrs = d.global_attrs

        for name, (dims, data, attrs) in d.coord_vars.items():
            all_variables[name] = DimensionScale(
                name, data, attrs=attrs, Netcdf4Dimid=Netcdf4Dimid
            )

        for name, size in d.dimensions.items():
            if name in all_variables:
                continue

            all_variables[name] = DimensionScale(
                name, size=size, Netcdf4Dimid=Netcdf4Dimid
            )

        for name, (dims, data, attrs) in d.aux_vars.items():
            DIMENSION_LIST = tuple((dim,) for dim in dims)
            all_variables[name] = Variable(
                name, data, attrs=attrs, DIMENSION_LIST=DIMENSION_LIST
            )

        for name, (dims, data, attrs) in d.data_vars.items():
            DIMENSION_LIST = tuple((dim,) for dim in dims)
            all_variables[name] = DataVariable(
                name, data, attrs=attrs, DIMENSION_LIST=DIMENSION_LIST
            )

            data_variable_names.append(name)

        self._all_variables = all_variables
        self._data_variable_names = data_variable_names

        # Verbosity
        if verbose == 1:
            print(repr(self))
        elif verbose == 2:
            print(self)
        elif verbose == 3:
            self.dump()
        elif verbose == 4:
            self.dump(metadata=True)
        elif verbose >= 5 or verbose == -1:
            self.dump(data=True)

    def __enter__(self):
        """Enter the runtime context for this file.

        :Returns:

            `File`
                The file itself.

        """
        return self

    def __exit__(self, _exc_type, _exc, _tb):
        """Exit the runtime context, closing the file."""
        self.close()

    def __getitem__(self, path):
        """Get a data or metadata variable or the File from its path.

        A leading ``/`` or ``./``, and a trailing ``/``, are all
        ignored. A path of ``"."`` or ``""`` returns the File itself.

        :Parameters:

            path: `str`
                The path of a variable, or of the file itself.

        :Returns:

            `File` or `Variable`
                The file itself if *path* is empty, otherwise the
                variable with that name.

        :Raises:

            `KeyError`
                If there is no such variable, or the path is nested.

            `TypeError`
                If *path* is not a string.

        """
        if not isinstance(path, str):
            raise TypeError("path must be a string")

        key = path
        if key == ".":
            return self

        if key.startswith("./"):
            key = key[2:]
        elif key.startswith("/"):
            key = key[1:]

        if key.endswith("/"):
            key = key[:-1]

        if not key:
            return self

        if "/" in key:
            raise KeyError(f"Nested paths are not supported: {path!r}")

        try:
            return self.variables[key]
        except KeyError:
            raise KeyError(f"{path!r} not found")

    def __iter__(self):
        """Return an iterator over the variable mapping keys.

        :Returns:

            `iterator`
                An iterator over the variable names.

        """
        return iter(self.variables)

    def __len__(self):
        """The number of data and metadata variables.

        :Returns:

            `int`

        """
        return len(self.variables)

    def __repr__(self):
        n_data = len(self._data_variable_names)
        n_metadata = len(self.variables) - n_data

        pd = "" if n_data == 1 else "s"
        pm = "" if n_metadata == 1 else "s"

        return (
            f"{self.filename}: "
            f"<{__package__}.{self.__class__.__name__}: "
            f"{n_data} data variable{pd}, "
            f"{n_metadata} metadata variable{pm}>"
        )

    def __str__(self):
        indent = "    "
        i1 = indent
        i2 = i1 + indent

        out = [repr(self)]
        out.append(f"{i1}Data variables:")
        out.extend(
            f"{i2}{name}: {var!r}" for name, var in self.data_variables.items()
        )
        out.append(f"{i1}Metadata variables:")
        out.extend(
            f"{i2}{name}: {var!r}"
            for name, var in self.metadata_variables.items()
        )
        return "\n".join(out)

    @property
    def data_variables(self):
        """The data variables.

        .. seealso:: `dimension_variables`, `metadata_variables`,
                     `variables`

        :Returns:

            `dict`
                The data variables, keyed by their names.

        """
        variables = self.variables
        return {name: variables[name] for name in self._data_variable_names}

    @property
    def dimension_variables(self):
        """The dimension coordinate variables.

        .. seealso:: `data_variables`, `metadata_variables`,
                     `variables`

        :Returns:

            `dict`
                The dimension variables, keyed by their names.

        """
        return {
            name: var
            for name, var in self.metadata_variables.items()
            if isinstance(var, DimensionScale)
        }

    @property
    def metadata_variables(self):
        """The metadata variables.

        .. seealso:: `dimension_variables`, `data_variables`,
                     `variables`

        :Returns:

            `dict`
                The metadata variables, keyed by their names.

        """
        data_variable_names = self._data_variable_names
        return {
            name: var
            for name, var in self.variables.items()
            if name not in data_variable_names
        }

    @property
    def variables(self):
        """All (data and metadata) variables.

        .. seealso:: `dimension_variables`, `data_variables`,
                     `metadata_variables`

        :Returns:

            `dict`
                The variables, keyed by their names.

        """
        return self._all_variables

    def dump(self, display=True, data=False, metadata=False, _level=0):
        """A full description of the dataset.

        :Parameters:

            display: `bool`, optional
                If False then return the description as a string. By
                default the description is printed.

            data: `bool`, optional
                If True then include a summary of each data and
                metadata variable's data array. If False (the default)
                then don't include these data summaries.

            metadata: `bool`, optional
                If True then include a summary of each metadata
                variable's data array. If False (the default) then
                don't include these data summaries.

        :Returns:

            `None` or `str`
                The description. If *display* is True then the
                description is printed and `None` is
                returned. Otherwise the description is returned as a
                string.

        """
        indent = "    "
        i0 = indent * _level
        i1 = indent * (_level + 1)
        i2 = indent * (_level + 2)

        lines = [f"{i0}{self!r}"]

        if self.attrs:
            lines.append(f"{i1}Attributes:")
            lines.extend(
                f"{i2}{name}: {value!r}" for name, value in self.attrs.items()
            )

        data_variables = self.data_variables
        if data_variables:
            lines.append(f"{i1}Data variables:")
            lines.extend(
                var.dump(display=False, data=data, _level=_level + 2)
                for var in data_variables.values()
            )

        metadata_variables = self.metadata_variables
        if metadata_variables:
            lines.append(f"{i1}Metadata variables:")
            lines.extend(
                var.dump(
                    display=False, data=data or metadata, _level=_level + 2
                )
                for var in metadata_variables.values()
            )

        out = "\n".join(lines)
        if not display:
            return out

        print(out)

    @property
    def consolidated_metadata(self):
        """Whether the metadata are in a contiguous block.

        Always `False`, as GRIB data are not stored in a block of
        metadata.

        :Returns:

            `bool`

        """
        return False

    @property
    def userblock_size(self):
        """Size of the user block in bytes (currently always 0).

        Provided for compatibility with the `pyfive` API.

        :Returns:

            `int`

        """
        return 0

    def close(self):
        """Close the dataset.

        This is currently a no-op, provided for compatibility with the
        `pyfive` API. The dataset holds no file handle of its own: any
        open GRIB file is managed (and cached) by `earthkit`, and is
        not released by this method.

        :Returns:

            `None`

        """
        pass

    def items(self):
        """A set-like object providing a view on the dataset's items.

        :Returns:

            `collections.abc.ItemsView`
                The ``(name, variable)`` pairs.

        """
        return self.variables.items()
