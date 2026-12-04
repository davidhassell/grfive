from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def data_dir():
    """Returns the absolute Path to the tests/data directory."""
    return Path(__file__).parent / "data"


@pytest.fixture
def write_grib(tmp_path):
    """Return a function that writes edited copies of a GRIB message.

    The function writes one message to a file for each list of
    ``(key, value)`` edits, all made to a clone of the first message
    of the source file, and returns the file's path.
    """
    import eccodes

    def write(src, name, edits_list):
        out = tmp_path / name
        with open(src, "rb") as f:
            handle = eccodes.codes_grib_new_from_file(f)

        with open(out, "wb") as o:
            for edits in edits_list:
                clone = eccodes.codes_clone(handle)
                for key, value in edits:
                    eccodes.codes_set(clone, key, value)

                eccodes.codes_write(clone, o)
                eccodes.codes_release(clone)

        eccodes.codes_release(handle)
        return out

    return write
