"""Tests of the CF time encoding helpers."""

import datetime

import cftime
import numpy as np
import pytest

from grfive.grib_constants import NC_FILL_DOUBLE, NC_FILL_INT64
from grfive.grib_time import (
    _cf_unit_scale_seconds,
    _encode_cf_datetime,
    _encode_cf_timedelta,
    _format_ref_year,
    _is_datetime_values,
    _is_timedelta_values,
    _select_cf_time_unit_from_seconds,
    _to_cftime_dt,
    _to_dt64_us,
)


@pytest.mark.parametrize(
    "td, values, units",
    [
        (np.timedelta64(3, "h"), [3], "hours"),
        (np.timedelta64(90, "s"), [90], "seconds"),
        (np.timedelta64(1500, "ms"), [1500], "milliseconds"),
        (np.timedelta64(1500001, "us"), [1500001], "microseconds"),
        (datetime.timedelta(hours=6), [6], "hours"),
        (datetime.timedelta(milliseconds=1500), [1500], "milliseconds"),
        (datetime.timedelta(microseconds=1), [1], "microseconds"),
    ],
)
def test_encode_timedelta_keeps_subsecond(td, values, units):
    """Fractional seconds are not truncated."""
    for vals in (np.array([td]), [td]):
        out, attrs = _encode_cf_timedelta(vals, {})
        assert out.tolist() == values
        assert attrs["units"] == units
        assert out.dtype == np.int64


def test_encode_timedelta_missing_and_attrs():
    """Missing values get a fill value; other attributes are kept."""
    vals = [datetime.timedelta(hours=1), None, float("nan")]
    out, attrs = _encode_cf_timedelta(vals, {"units": "hours", "a": 1})
    assert out.tolist() == [1, NC_FILL_INT64, NC_FILL_INT64]
    assert attrs["_FillValue"] == NC_FILL_INT64
    assert attrs["units"] == "hours"
    assert attrs["a"] == 1

    # Existing units that can't represent the values are replaced
    out, attrs = _encode_cf_timedelta(
        [datetime.timedelta(minutes=30)], {"units": "hours"}
    )
    assert out.tolist() == [1800]
    assert attrs["units"] == "seconds"

    # Integers are taken as seconds
    out, attrs = _encode_cf_timedelta([7200, 3600], {})
    assert out.tolist() == [2, 1]
    assert attrs["units"] == "hours"

    # No valid values
    out, attrs = _encode_cf_timedelta(np.array(["NaT"], "m8[s]"), {})
    assert out.tolist() == [NC_FILL_INT64]
    assert attrs["units"] == "seconds"


def test_cf_unit_scale_seconds():
    assert _cf_unit_scale_seconds("us since 2000-01-01") == 1e-6
    assert _cf_unit_scale_seconds("milliseconds") == 1e-3
    assert _cf_unit_scale_seconds("s") == 1.0
    assert _cf_unit_scale_seconds("minutes") == 60.0
    assert _cf_unit_scale_seconds("Hours since 2000-01-01") == 3600.0
    assert _cf_unit_scale_seconds("days") == 86400.0
    assert _cf_unit_scale_seconds("fortnights") is None
    assert _cf_unit_scale_seconds(None) is None


def test_value_type_detection():
    assert _is_datetime_values(np.array(["2000-01-01"], "M8[s]"))
    assert _is_datetime_values([datetime.datetime(2000, 1, 1)])
    assert _is_datetime_values([cftime.DatetimeNoLeap(2000, 1, 1)])
    assert not _is_datetime_values([1, 2])
    assert _is_timedelta_values(np.array([1], "m8[s]"))
    assert _is_timedelta_values([datetime.timedelta(1)])
    assert not _is_timedelta_values([1, 2])


def test_to_dt64_us():
    assert np.isnat(_to_dt64_us(None))
    assert np.isnat(_to_dt64_us(float("nan")))
    aware = datetime.datetime(
        2000, 1, 1, 12, tzinfo=datetime.timezone(datetime.timedelta(hours=2))
    )
    assert _to_dt64_us(aware) == np.datetime64("2000-01-01T10:00:00", "us")
    assert _to_dt64_us("2000-01-02") == np.datetime64("2000-01-02", "us")


def test_to_cftime_dt():
    assert _to_cftime_dt(None, "noleap", cftime) is None
    assert _to_cftime_dt(float("nan"), "noleap", cftime) is None
    assert _to_cftime_dt(np.datetime64("NaT", "s"), "noleap", cftime) is None

    got = _to_cftime_dt(
        np.datetime64("2001-03-04T05:06:07.000008"), "noleap", cftime
    )
    assert (got.year, got.month, got.day) == (2001, 3, 4)
    assert (got.hour, got.minute, got.second, got.microsecond) == (5, 6, 7, 8)
    assert got.calendar == "noleap"

    aware = datetime.datetime(
        2000, 1, 2, 1, tzinfo=datetime.timezone(datetime.timedelta(hours=2))
    )
    got = _to_cftime_dt(aware, "360_day", cftime)
    assert (got.day, got.hour) == (1, 23)
    assert got.calendar == "360_day"

    same = cftime.DatetimeNoLeap(2000, 2, 3)
    assert _to_cftime_dt(same, "noleap", cftime) is same
    other = _to_cftime_dt(same, "360_day", cftime)
    assert other.calendar == "360_day"
    assert (other.month, other.day) == (2, 3)

    # Dates that don't exist in the target calendar
    for x, calendar in (
        (datetime.datetime(2000, 1, 31), "360_day"),
        (np.datetime64("2000-02-29"), "noleap"),
        (cftime.DatetimeGregorian(2000, 2, 29), "noleap"),
    ):
        with pytest.raises(ValueError, match=f"{calendar!r} calendar"):
            _to_cftime_dt(x, calendar, cftime)

    with pytest.raises(TypeError):
        _to_cftime_dt("not a date", "noleap", cftime)


def test_select_time_unit_and_ref_year():
    assert _select_cf_time_unit_from_seconds(np.array([])) == "days"
    assert _select_cf_time_unit_from_seconds(np.array([0, 86400.0])) == "days"
    assert _select_cf_time_unit_from_seconds(np.array([0, 3600.0])) == "hours"
    assert _select_cf_time_unit_from_seconds(np.array([0, 30.0])) == "seconds"
    assert _select_cf_time_unit_from_seconds(np.array([86400.0])) == "days"
    assert _select_cf_time_unit_from_seconds(np.array([7200.0])) == "hours"
    assert _select_cf_time_unit_from_seconds(np.array([61.0])) == "seconds"
    assert _select_cf_time_unit_from_seconds(np.array([0.5])) == "seconds"
    assert _format_ref_year(2026) == "2026"
    assert _format_ref_year(-50) == "-0050"


def test_encode_datetime_proleptic_gregorian():
    vals = np.array(
        ["2000-01-01T00", "2000-01-01T06", "NaT"], dtype="datetime64[s]"
    )
    out, attrs = _encode_cf_datetime(vals, {})
    assert out[:2].tolist() == [0.0, 6.0]
    assert out[2] == NC_FILL_DOUBLE
    assert attrs["units"] == "hours since 2000-01-01"
    assert attrs["calendar"] == "proleptic_gregorian"
    assert attrs["_FillValue"] == NC_FILL_DOUBLE

    # Python datetimes and no valid values
    out, attrs = _encode_cf_datetime([datetime.datetime(2000, 1, 3)], {})
    assert out.tolist() == [2.0]
    assert attrs["units"] == "days since 2000-01-01"

    out, attrs = _encode_cf_datetime([None], {})
    assert out[0] == NC_FILL_DOUBLE
    assert attrs["units"] == "days since 1970-01-01"


def test_encode_datetime_cftime():
    vals = [cftime.DatetimeNoLeap(2001, 1, 1), None, np.datetime64("NaT", "s")]
    out, attrs = _encode_cf_datetime(vals, {}, calendar="noleap")
    assert out[0] == 0.0
    assert out[1] == NC_FILL_DOUBLE
    assert attrs["calendar"] == "noleap"
    assert attrs["units"].endswith("since 2001-01-01")

    out, attrs = _encode_cf_datetime(
        [np.datetime64("2001-01-02"), np.datetime64("2001-01-03")],
        {},
        calendar="360_day",
    )
    assert out.tolist() == [1.0, 2.0]
    assert attrs["units"] == "days since 2001-01-01"

    out, attrs = _encode_cf_datetime([None], {}, calendar="360_day")
    assert out[0] == NC_FILL_DOUBLE
    assert attrs["units"] == "days since 1970-01-01"
