"""UI components package."""

from .sidebar import render_sidebar
from .natural_language_tab import render_natural_language_tab
from .manual_query_tab import render_manual_query_tab
from .history_tab import render_history_tab
from .dashboard_tab import render_dashboard_tab
from .architecture_tab import render_architecture_tab
from .batch_import_tab import render_batch_import_tab

__all__ = [
    'render_sidebar',
    'render_natural_language_tab',
    'render_manual_query_tab',
    'render_history_tab',
    'render_dashboard_tab',
    'render_architecture_tab',
    'render_batch_import_tab'
]
