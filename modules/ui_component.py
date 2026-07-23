import os
import streamlit.components.v1 as components
from pathlib import Path

# The path to the 'ui' directory containing index.html, style.css, and app.js
_ui_dir = (Path(__file__).parent.parent / "ui").resolve()

# Declare the component
_hire_sense_ui = components.declare_component(
    "hire_sense_ui",
    path=str(_ui_dir)
)

def render_ui(initial_data=None, key=None):
    """
    Renders the custom HireSense HTML/JS/CSS UI.
    Returns any data sent back from the JS frontend via setComponentValue.
    """
    if initial_data is None:
        initial_data = {}
    return _hire_sense_ui(initial_data=initial_data, key=key)
