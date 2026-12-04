"""A read-only, `pyfive`-like view of GRIB datasets.

`grfive` deliberately mirrors the API of `pyfive` and `umfive`: a
`File` presents the contents of a GRIB file as the groups, dimensions
and variables of a netCDF-4 (HDF5) dataset, with CF metadata. The
GRIB is read with `earthkit`.

"""

from .high_level import File
from .variable import DataVariable, DimensionScale, Variable
