# Configuration file for the Sphinx documentation builder.

# -- Project information

import os

project = 'SERCpy'
copyright = '2026, SERC Chile'
author = 'Adrian Riebel'

release = '0.5.3'
version = '0.5'

# -- General configuration

extensions = [
    'sphinx.ext.duration',
    'sphinx.ext.doctest',
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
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
                            ('Attributes updated by compute_outputs', 'params_style'),
                            ('Attributes updated by update_state', 'params_style' ) ] # Old: ('Methods', 'params_style')

# -- Custom "Methods" section
# Looks like napoleon's "params_style", but a method name written as a link
# (e.g. :doc:`...` or :meth:`...`) is not wrapped in bold, because bold text
# would turn the link into plain text. custom.css makes those links bold.
import re
from sphinx.ext.napoleon.docstring import GoogleDocstring

_BOLD_LINK = re.compile(r'\*\*(:[\w:.+-]+:`[^`]*`)\*\*')

def _parse_methods_section(self, section):
    lines = self._format_fields(section, self._consume_fields())
    return [_BOLD_LINK.sub(r'\1', line) for line in lines]

_original_load_custom_sections = GoogleDocstring._load_custom_sections

def _load_custom_sections(self):
    _original_load_custom_sections(self)
    self._sections['methods'] = self._parse_methods_section

GoogleDocstring._parse_methods_section = _parse_methods_section
GoogleDocstring._load_custom_sections = _load_custom_sections

# END: -- Custom "Methods" section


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

html_baseurl = os.environ.get("READTHEDOCS_CANONICAL_URL", "")
html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
html_css_files = ['custom.css']
html_theme_options = {
    "navigation_depth": 4,
    "collapse_navigation": False,
    "titles_only": False,
}

# -- Docstring section titles
# Font size of ALL section titles inside docstrings ("Parameters", "Returns",
# "Attributes", "Methods", "Examples", "Notes", ...). Any CSS size works:
# "100%" = normal size, "115%", "1.2em", "18px", ...
docstring_section_title_size = "130%"

# Space between each of those titles and the first item below it
# (e.g. "0.4em", "0.8em", "10px", "0" for no space at all).
docstring_section_title_gap = "0.6em"

# Space ABOVE each of those titles, i.e. between the title and whatever comes
# before it (the description text, or the end of the previous section).
docstring_section_title_space_above = "1.0em"

def _write_docstring_section_css(app, exception):
    # Writes _static/docstring-sections.css into the built site; custom.css
    # reads the size from the --docstring-section-title-size variable.
    if exception is None and app.builder.format == 'html':
        path = os.path.join(app.outdir, '_static', 'docstring-sections.css')
        with open(path, 'w') as f:
            f.write(':root {\n'
                    '    --docstring-section-title-size: %s;\n'
                    '    --docstring-section-title-gap: %s;\n'
                    '    --docstring-section-title-space-above: %s;\n'
                    '}\n' % (docstring_section_title_size,
                             docstring_section_title_gap,
                             docstring_section_title_space_above))

def fix_home_canonical(app, pagename, templatename, context, doctree):
    """Point the home page's canonical URL to the root instead of index.html.

    Parameters
    ----------
    app : sphinx.application.Sphinx
        The Sphinx application.
    pagename : str
        Name of the page being rendered.
    templatename : str
        Name of the template used to render the page.
    context : dict
        Template context, modified in place.
    doctree : docutils.nodes.document or None
        Doctree of the page, if it comes from a source file.
    """
    if pagename == "index" and context.get("pageurl"):
        context["pageurl"] = context["pageurl"].removesuffix("index.html")

def setup(app):
    app.add_css_file('docstring-sections.css')
    app.connect('build-finished', _write_docstring_section_css)
    app.connect('html-page-context', fix_home_canonical)

# -- Options for EPUB output
epub_show_urls = 'footnote'
