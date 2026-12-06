# Configuration file for the Sphinx documentation builder.

# -- Project information

project = 'SERCpy'
copyright = '2026, SERC Chile'
author = 'Adrian Riebel'

release = '0.2.3'
version = '0.2'

# -- General configuration

extensions = [
    'sphinx.ext.duration',
    'sphinx.ext.doctest',
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.napoleon',
    'sphinx.ext.intersphinx',
    'nbsphinx',
    'sphinx_new_tab_link',
]

autosummary_generate_overwrite = False

# Make the compiler interpret backticks (`word`) as code-like text
default_role = "literal"

# -- Options for autodoc / napoleon
autodoc_class_signature = "separated"
autodoc_typehints = "description"
#add_module_names = False
autodoc_default_options = {
    'exclude-members': '__init__, __new__',
}
napoleon_custom_sections = [('Attributes', 'params_style'),
                            'Methods' ] # Old: ('Methods', 'params_style')

napoleon_use_param = False

# Prevent Notebooks from being executed
nbsphinx_execute = 'never'

intersphinx_mapping = {
    'python': ('https://docs.python.org/3/', None),
    'sphinx': ('https://www.sphinx-doc.org/en/master/', None),
}
intersphinx_disabled_domains = ['std']

templates_path = ['_templates']

# -- Options for HTML output

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
html_css_files = ['custom.css']
html_theme_options = {
    "navigation_depth": 4,
    "collapse_navigation": False,
    "titles_only": False,
}

# -- Options for EPUB output
epub_show_urls = 'footnote'
