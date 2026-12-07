# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import datetime
import re
from importlib.metadata import version as _package_version

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = "grfive"
copyright = f"{datetime.date.today().year}, grfive Development Team"
author = "grfive Development Team"

# The release number of the installed package, without any development
# or local version suffix (e.g. "0.4.0" from
# "0.4.0.dev5+g1a2b3c4.d2026")
version = re.match(r"\d+(\.\d+)*", _package_version("grfive")).group()
release = version

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "sphinx.ext.extlinks",
]

# Tell Intersphinx where to find the documentation mappings for other
# libraries
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
}

templates_path = ["_templates"]
exclude_patterns = []

# Force all code blocks to wrap long lines cleanly
pygments_style = "sphinx"
sphinx_elements = {
    "preamble": r"\usepackage{fvextra}\fvset{breaklines=true}",
}

html_codeblock_linenos_style = "inline"

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "furo"

# Tell Sphinx to parse internal page headers down to the level you
# want (h2/h3)
html_toc_object_entries_type = "domain"

html_theme_options = {
    "sidebar_hide_name": False,
    # This prevents Furo froqm aggressively hiding collapsed child
    # components
    "navigation_with_keys": True,
}

# Force single backticks to automatically link to Python documentation
# objects
default_role = "py:obj"


def setup(app):
    """Inject the custom.css file into the build."""
    app.add_css_file("custom.css")
