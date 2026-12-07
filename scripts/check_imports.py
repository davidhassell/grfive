"""Check that ``import grfive`` only imports cheap modules.

Run as a pre-release check::

    python scripts/check_imports.py

By policy, importing grfive may only import the Python standard
library, grfive itself, and the approved modules in ``ALLOWED_EXTRA``
(currently only numpy). Anything else (earthkit, netCDF4,
pyproj, ...) must be imported lazily, when first needed. Special
cases are considered individually, and approved ones are added to
``ALLOWED_EXTRA`` below with a reason.

Exits with status 1 if any other module is imported.

"""

import subprocess
import sys

# Approved top-level modules, besides the standard library and grfive
# itself. Map each module name to the reason that it is allowed.
ALLOWED_EXTRA = {"numpy": "the array library that grfive is built on"}

ALWAYS_ALLOWED = {"grfive"}

# Imported by the interpreter's environment, not by grfive
ENVIRONMENT = {"sitecustomize", "usercustomize"}

CODE = (
    "import sys; before = set(sys.modules); import grfive; "
    "print('\\n'.join(sorted(set(sys.modules) - before)))"
)


def imported_top_level_modules(code=CODE):
    """Return the top-level modules that ``import grfive`` imports."""
    out = subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return {name.split(".")[0] for name in out.split()}


def main():
    allowed = (
        set(sys.stdlib_module_names)
        | ALWAYS_ALLOWED
        | ENVIRONMENT
        | set(ALLOWED_EXTRA)
    )
    bad = sorted(
        m
        for m in imported_top_level_modules()
        if m not in allowed and not m.startswith("_")
    )
    extra = ", ".join(sorted(ALLOWED_EXTRA))
    if bad:
        print(
            "FAIL: 'import grfive' imports modules that are neither in "
            f"the standard library nor approved ({extra}): {bad}"
        )
        return 1

    print(
        "OK: 'import grfive' imports only the standard library and the "
        f"approved modules ({extra})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
