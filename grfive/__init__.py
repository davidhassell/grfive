"""A read-only, `pyfive`-like view of GRIB datasets.

`grfive` deliberately mirrors the API of `pyfive` and `umfive`: a
`File` presents the contents of a GRIB file as the groups, dimensions
and variables of a netCDF-4 (HDF5) dataset, with CF metadata. The GRIB
is read with `earthkit`.

"""

from importlib.metadata import PackageNotFoundError, version

from .high_level import File
from .variable import DataVariable, DimensionScale, Variable

__date__ = "2026-12-07"

try:
    __version__ = version("grfive")
except PackageNotFoundError as exc:
    msg = (
        "grfive package not found, please run `pip install -e .` before "
        "importing the package."
    )
    raise PackageNotFoundError(msg) from exc
