# Sphinx configuration for the obs_vista documentation.
#
# The pages are plain reStructuredText, so the docs build without the LSST
# Science Pipelines installed (as on Read the Docs).

project = "obs_vista"
copyright = "2019-2026, University of Southampton and contributors"
author = "Raphael Shirley"

extensions = []

master_doc = "index"
templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "furo"
html_title = "obs_vista"
