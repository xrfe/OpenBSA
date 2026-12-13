# Configuration file for the Sphinx documentation builder.

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# -- Project information -----------------------------------------------------
project = 'OpenBSA'
copyright = '2025, OpenBSA Team'
author = 'OpenBSA Team'
release = '2.5'

# -- General configuration ---------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.intersphinx',
    'sphinx_rtd_theme',
    'autoapi.extension',
    'myst_parser',
]

# AutoAPI configuration
autoapi_dirs = ['../modules']
autoapi_root = 'api'
# Use the importable package name rather than the local checkout directory name.
autoapi_python_use_implicit_namespaces = True
autoapi_ignore = [
    '*migrations*',
    # The maintained parameter API is in modules/parameters.
    '*/simulations/parameters/*',
    # Standalone plotting script with no importable API.
    '*/simulations/calculate_ocv.py',
]
autoapi_python_class_content = 'both'
autoapi_options = [
    'members', 'undoc-members', 'private-members', 'show-inheritance',
    'show-module-summary', 'special-members',
]
viewcode_follow_imported_members = False

# AutoAPI cannot follow OpenBSA's lazy package exports. The API reference
# documents the defining modules, keeping runtime import behavior intact.
suppress_warnings = ['autoapi.python_import_resolution']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', 'legacy-tests', 'PYPI.md']

# -- Options for HTML output -------------------------------------------------
html_theme = 'sphinx_rtd_theme'
html_logo = '../assets/OpenLi.png'
html_theme_options = {
    'logo_only': True,
    'navigation_depth': 4,
    'collapse_navigation': False,
    'sticky_navigation': True,
}

# -- Extension configuration -------------------------------------------------
napoleon_google_docstring = True
napoleon_numpy_docstring = True
napoleon_include_init_with_doc = False
napoleon_include_private_with_doc = False

intersphinx_mapping = {
    'python': ('https://docs.python.org/3/', None),
    'plotly': ('https://plotly.com/python-api-reference/', None),
}

# Markdown support
source_suffix = {
    '.rst': 'restructuredtext',
    '.md': 'markdown',
}
myst_heading_anchors = 6
