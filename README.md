# grfive

`grfive` gives a read-only, [`pyfive`](https://github.com/NCAS-CMS/pyfive)-like
view of GRIB datasets: a `grfive.File` presents the contents of GRIB
data as the groups, dimensions and variables of a netCDF-4 (HDF5)
dataset, with CF metadata. The GRIB messages are read and grouped with
[`earthkit`](https://github.com/ecmwf/earthkit-data), which also
supplies some of the CF metadata (standard names, units, long names
and horizontal coordinates). `grfive` uses these, with many additional
GRIB keys, to complete the CF interpretation.

The name has no connection with a "GRIB edition 5": the two letters
match those of `pyfive` and `umfive`.

## Usage

```python
>>> import grfive
>>> f = grfive.File("data.grib")
>>> t = f["t"]
>>> t.shape, t.dimensions, t.attrs["standard_name"]
((6, 7, 12), ('level', 'latitude', 'longitude'), 'air_temperature')
>>> values = t[...]
```

Variable data are read lazily, and lazy reads from the same GRIB
source are thread-safe.

## Installation

```console
$ pip install -e .[test]
```

## Tests

```console
$ pytest
```
