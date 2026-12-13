import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

repository_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repository_root / "src"))

with (repository_root / "pyproject.toml").open("rb") as project_file:
    project_metadata = tomllib.load(project_file)["project"]

project = 'PySubsea'
copyright = '2026, Subsea Energies'
author = 'Subsea Energies'
version = project_metadata["version"]
release = f"v{version}"

extensions = [
    'sphinx.ext.todo',
    'sphinx.ext.viewcode',
    'sphinx.ext.autosummary',
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.mathjax'
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# Napoleon settings
napoleon_google_docstring = False
napoleon_numpy_docstring = True
napoleon_custom_sections = [('Equation', 'notes_style')]
autosummary_generate = True  # Automatically generate summary tables and stub files

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'pydata_sphinx_theme'
html_static_path = ['_static']
html_css_files = ['custom.css']
html_js_files = ['custom.js']

html_sidebars = {
    "**": ["search-field", "sidebar-nav-bs"]  # Show the sidebar and search field everywhere
}

html_baseurl = 'https://py-subsea.github.io/py-subsea/'

html_show_sourcelink = False

autodoc_member_order = 'bysource'

html_theme_options = {
    "show_nav_level": 2,               # Show second-level navigation
    "show_toc_level": 3,               # Show third-level navigation
    "collapse_navigation": False,      # Collapses the submenus in the sidebar
    "navigation_depth": 4,             # Sidebar navigation depth
    "navigation_with_keys": True,
    "icon_links": [                    # Icons in the top bar (e.g., GitHub)
        {
            "name": "GitHub",
            "url": "https://py-subsea.github.io/py-subsea/",
            "icon": "fab fa-github",
        },
    ],
    "footer_start": ["copyright"],      # Footer customization
    "logo": {
        "image_light": "_static/logo.png",
        "image_dark": "_static/logo.png",
    }
}