"""Tests of the public GRIB API: `grfive.File`."""

import gc
import glob
import io
import pathlib

import earthkit.data as ekd
import numpy as np
import pytest

from grfive import File
from grfive.grib_to_netcdf import _parse_options


@pytest.fixture
def tuv(data_dir):
    return str(data_dir / "tuv_pl.grib")


def _reference(path):
    with File(path) as f:
        return {n: np.asarray(f[n][...]) for n in ("t", "u", "v")}


def test_file_mapping_interface(tuv):
    """`File` is a read-only mapping of netCDF-like objects."""
    with File(tuv) as f:
        assert {"t", "u", "v", "level", "latitude", "longitude"} <= set(f)
        assert len(f) == len(list(f))
        assert f.attrs["Conventions"].startswith("CF-")
        assert f.attrs["institution"] == "ECMWF"

        t = f["t"]
        assert t.shape == (6, 7, 12)
        assert t.dimensions == ("level", "latitude", "longitude")
        assert t.attrs["standard_name"] == "air_temperature"
        assert t.dtype == np.dtype("float32") or t.dtype.kind == "f"

        level = f["level"]
        assert level.attrs["standard_name"] == "air_pressure"
        np.testing.assert_array_equal(
            level[...], [1000, 850, 700, 500, 400, 300]
        )

        with pytest.raises(KeyError):
            f["no_such_variable"]

        # Variables can be indexed without reading everything
        np.testing.assert_array_equal(t[1, 2:4, ::3], t[...][1, 2:4, ::3])

    # Reading is still possible after closing
    assert t[...].shape == (6, 7, 12)


def test_variable_array_dtype(tuv):
    """`np.asarray` on a variable honours the requested dtype."""
    with File(tuv) as f:
        for name in ("t", "level"):
            v = f[name]
            expected = v[...]
            assert np.asarray(v).dtype == expected.dtype
            np.testing.assert_array_equal(np.asarray(v), expected)

            out = np.asarray(v, dtype="float64")
            assert out.dtype == np.dtype("float64")
            np.testing.assert_array_equal(out, expected.astype("float64"))

            # The copy keyword is accepted (and ignored)
            out = np.asarray(v, dtype="float32", copy=True)
            assert out.dtype == np.dtype("float32")


def test_file_rejects_bad_arguments(tuv):
    """Writing and unknown keywords are errors."""
    with pytest.raises(ValueError):
        File(tuv, mode="w")

    with pytest.raises(TypeError):
        File(tuv, calendar="365_day")

    with pytest.raises(ValueError, match="lazy_load"):
        File(tuv, profile_options={"lazy_load": False})


def test_file_path_normalisation(tuv):
    """Only ./, / and trailing / are stripped from variable paths."""
    with File(tuv) as f:
        t = f["t"]
        assert f["/t"] is t
        assert f["./t"] is t
        assert f["t/"] is t
        for root in (".", "", "/", "./"):
            assert f[root] is f

        for bad in (".t", "../t", "x/t", "missing"):
            with pytest.raises(KeyError):
                f[bad]

        with pytest.raises(TypeError):
            f[1]


def test_file_has_no_groups_or_dimensions(tuv):
    """Group and dimension attributes of netCDF4 are not provided."""
    with File(tuv) as f:
        assert not hasattr(f, "groups")
        assert not hasattr(f, "dimensions")


def test_file_filename_is_not_normalised(tuv):
    """Strings are kept as given, which matters for URLs."""
    path = tuv.replace("tuv_pl", "./tuv_pl")
    with File(path) as f:
        assert f.filename == path

    with File(pathlib.Path(tuv)) as f:
        assert f.filename == tuv


def test_file_options_take_effect(tuv):
    """The sectioned options change the file that is made."""
    with File(tuv, cf_mapping={"decreasing_atmos_pressure": False}) as f:
        np.testing.assert_array_equal(
            f["level"][...], [300, 400, 500, 700, 850, 1000]
        )

    with File(tuv, cf_mapping={"squeeze": False}) as f:
        assert f["t"].shape == (1, 1, 1, 6, 7, 12)
        assert f["t"].dimensions[:3] == (
            "member",
            "forecast_reference_time",
            "step",
        )

    with File(tuv, cf_mapping={"calendar": "365_day"}) as f:
        assert f["time"].attrs["calendar"] == "365_day"


def test_file_data_matches_earthkit(tuv):
    """Data are the earthkit field values at each level."""
    fields = ekd.from_source("file", tuv).to_fieldlist()
    with File(tuv) as f:
        levels = f["level"][...]
        for name, short in (("t", "t"), ("u", "u"), ("v", "v")):
            for field in fields.sel(shortName=short):
                (i,) = np.flatnonzero(levels == field.metadata("level"))
                np.testing.assert_array_equal(
                    f[name][i], field.to_numpy().astype(f[name].dtype)
                )


def _inputs(tuv):
    data = pathlib.Path(tuv).read_bytes()
    fields = ekd.from_source("file", tuv).to_fieldlist()
    import fsspec

    return {
        "path": tuv,
        "pathlib": pathlib.Path(tuv),
        "bytes": data,
        "bytearray": bytearray(data),
        "bytesio": io.BytesIO(data),
        "openfile": open(tuv, "rb"),
        "fsspec_openfile": fsspec.open(tuv, "rb"),
        "fsspec_uri": f"local://{tuv}",
        "fieldlist": fields,
        "source": ekd.from_source("file", tuv),
    }


@pytest.mark.parametrize(
    "kind",
    [
        "path",
        "pathlib",
        "bytes",
        "bytearray",
        "bytesio",
        "openfile",
        "fsspec_openfile",
        "fsspec_uri",
        "fieldlist",
        "source",
    ],
)
def test_file_input_types(tuv, kind):
    """All documented input types give identical data."""
    reference = _reference(tuv)
    obj = _inputs(tuv)[kind]
    try:
        with File(obj) as f:
            for name, expected in reference.items():
                np.testing.assert_array_equal(f[name][...], expected)
    finally:
        if hasattr(obj, "close"):
            obj.close()


@pytest.mark.parametrize("data", [b"", b"not a grib file"])
def test_file_without_grib_messages(data):
    """Input with no GRIB messages gives a clear error."""
    with pytest.raises(ValueError, match="No GRIB messages"):
        File(data)


def test_file_missing_path(tmp_path):
    with pytest.raises(FileNotFoundError):
        File(str(tmp_path / "missing.grib"))


def test_file_bad_source_name(tuv):
    with pytest.raises(NameError):
        File(tuv, from_source_options={"name": "no_such_source"})


def test_parse_options():
    """Sectioned options are validated strictly and not modified."""
    mapping = {"calendar": "365_day", "squeeze": False}
    source = {"name": "file", "x": 1}
    profile = {"name": "grib", "extra_dims": ["step"]}
    assert _parse_options(mapping, source, profile) == (
        {
            "calendar": "365_day",
            "decreasing_atmos_pressure": True,
            "squeeze": False,
            "icon_grid_file": None,
            "derive_bounds": True,
        },
        "file",
        {"x": 1},
        "grib",
        {"extra_dims": ["step"]},
    )
    assert source == {"name": "file", "x": 1}
    assert profile["name"] == "grib"

    assert _parse_options(None, None, "mars")[3] == "mars"
    assert _parse_options(None, None, None)[3] == "auto"

    for args in (
        ({"calender": "365_day"}, None, None),
        (None, None, {"squeeze": False}),
        ("365_day", None, None),
    ):
        with pytest.raises((ValueError, TypeError)):
            _parse_options(*args)


def test_file_repr_str_dump(tuv):
    f = File(tuv)

    assert repr(f).endswith(
        "<grfive.File: 3 data variables, 10 metadata variables>"
    )
    assert list(f.data_variables) == ["t", "u", "v"]
    assert list(f.dimension_variables) == [
        "level",
        "latitude",
        "longitude",
        "bnds",
    ]
    assert set(f.data_variables) | set(f.metadata_variables) == set(f)

    s = str(f)
    assert s.startswith(repr(f))
    assert "t: <grfive.DataVariable: t, shape=(6, 7, 12)" in s

    d = f.dump(display=False)
    assert "Conventions: 'CF-1.13'" in d
    assert "standard_name: 'air_temperature'" in d
    assert len(f.dump(display=False, data=True)) > len(d)


def test_dump_reports_unreadable_data(tuv, monkeypatch):
    """`dump(data=True)` says so when the data can't be read."""
    from grfive.variable import Variable

    def fail(self, key):
        raise OSError("disk on fire")

    f = File(tuv)
    monkeypatch.setattr(Variable, "__getitem__", fail)
    out = f["t"].dump(display=False, data=True)
    assert "Data could not be read: OSError: disk on fire" in out
    assert "Data float" not in out


def test_variable_pyfive_compat(tuv):
    """Variables expose the pyfive-style read-only properties."""
    with File(tuv) as f:
        t = f["t"]
        assert len(t) == 6
        assert t.ndim == 3
        assert t.size == 6 * 7 * 12
        assert t.chunks == (1, 7, 12)
        assert t.maxshape == t.shape
        assert t.__orthogonal_indexing__ is True
        assert t.compression is None
        assert t.compression_opts is None
        assert t.dims is None
        assert t.fletcher32 is False
        assert t.scaleoffset is None
        assert t.shuffle is False
        assert t.fillvalue == t.attrs.get(
            "missing_value", t.attrs.get("_FillValue")
        )

        level = f["level"]
        assert level.has_coordinates
        assert level.dimensions == ("level",)
        assert len(level) == 6


def test_variable_classes_direct():
    """Directly constructed variables validate their arguments."""
    from grfive import DimensionScale, Variable

    ds = DimensionScale("x", size=4)
    assert ds.shape == (4,)
    assert not ds.has_coordinates
    assert ds.dimensions == ("x",)

    with pytest.raises(ValueError, match="1-d"):
        DimensionScale("x", data=np.zeros((2, 2)))

    scalar = Variable("s", data=np.array(1.0))
    assert scalar.dimensions == ()
    with pytest.raises(TypeError, match="unsized"):
        len(scalar)

    with pytest.raises(ValueError, match="DIMENSION_LIST"):
        Variable("v", data=np.zeros(3))

    with pytest.raises(ValueError, match="same number"):
        Variable("v", data=np.zeros(3), DIMENSION_LIST=())


def test_variable_construction(tuv):
    """Variables need data, copy their attrs, and always copy data."""
    from grfive import Variable

    with pytest.raises(ValueError, match="must have data"):
        Variable("x", None)

    attrs = {"units": "m"}
    var = Variable("x", np.arange(3), attrs=attrs, DIMENSION_LIST=((),))
    assert attrs == {"units": "m"}
    assert var.attrs["units"] == "m"

    with File(tuv) as f:
        t = f["t"]
        np.testing.assert_array_equal(np.asarray(t, copy=True), t[...])
        with pytest.raises(ValueError, match="copy"):
            t.__array__(copy=False)


def _spooled_files(directory):
    return glob.glob(str(directory / "grfive-*.grib"))


@pytest.fixture
def cache_dir(tmp_path):
    """Use a private earthkit cache directory for the spool files."""
    from earthkit.data import config

    with config.temporary("user-cache-directory", str(tmp_path)):
        yield tmp_path


def test_streams_are_spooled_to_disk_until_unused(tuv, cache_dir):
    """A stream is copied to a temporary file that outlives the File.

    The file is only deleted once no array can read from it.
    """
    expected = _reference(tuv)["t"]
    with open(tuv, "rb") as fobj:
        stream = io.BytesIO(fobj.read())

    f = File(stream)
    t = f["t"]
    assert len(_spooled_files(cache_dir)) == 1

    del f
    gc.collect()
    assert len(_spooled_files(cache_dir)) == 1
    np.testing.assert_array_equal(t[...], expected)

    del t
    gc.collect()
    assert _spooled_files(cache_dir) == []


def test_spooled_file_outlives_the_original_of_a_copied_array(tuv, cache_dir):
    """A deep copy of an array keeps the spooled file alive."""
    import copy

    with open(tuv, "rb") as fobj:
        stream = io.BytesIO(fobj.read())

    f = File(stream)
    t = f["t"]
    t_copy = copy.deepcopy(t)
    del f, t
    gc.collect()
    assert len(_spooled_files(cache_dir)) == 1
    assert t_copy[...].shape == t_copy.shape

    del t_copy
    gc.collect()
    assert _spooled_files(cache_dir) == []


def test_spooled_stream_without_grib_leaves_no_file(cache_dir):
    """Failed conversions don't leave temporary files behind."""
    with pytest.raises(ValueError, match="No GRIB messages"):
        File(io.BytesIO(b"not a grib file"))

    assert _spooled_files(cache_dir) == []


def test_local_file_object_is_indexed_in_place(tuv, cache_dir):
    """An open local file is not copied."""
    expected = _reference(tuv)["t"]
    with open(tuv, "rb") as fobj, File(fobj) as f:
        assert _spooled_files(cache_dir) == []
        np.testing.assert_array_equal(f["t"][...], expected)


def test_decompressing_file_object_is_spooled(tuv, cache_dir, tmp_path):
    """A gzip stream has a name but is not the GRIB file itself."""
    import gzip
    import shutil

    gz = tmp_path / "tuv.grib.gz"
    with open(tuv, "rb") as src, gzip.open(gz, "wb") as dst:
        shutil.copyfileobj(src, dst)

    expected = _reference(tuv)["t"]
    with gzip.open(gz, "rb") as fobj, File(fobj) as f:
        assert len(_spooled_files(cache_dir)) == 1
        np.testing.assert_array_equal(f["t"][...], expected)


def test_dimension_scale_needs_data_or_size():
    """A dimension scale with neither data nor size is an error."""
    from grfive.variable import DimensionScale

    with pytest.raises(ValueError, match="data or size"):
        DimensionScale("x")

    assert DimensionScale("x", size=3).shape == (3,)
