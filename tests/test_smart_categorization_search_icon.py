"""Regression test: the Smart Categorization category field ("type to
search categories...") had no visual affordance signaling it's an
interactive search field - no border, no icon, nothing distinguishing it
from a plain text field. Added a search icon label beside it, matching
the app's one existing convention for this (e.g.
client_management_frame.py's search box) - there is no border/bootstyle
precedent anywhere in this codebase for signaling this instead.
"""
import inspect

import pytest

from view.smart_categorization_frame import SmartCategorizationFrame


@pytest.mark.unit
def test_search_icon_created_before_the_category_entry():
    source = inspect.getsource(SmartCategorizationFrame.create_widgets)
    icon_pos = source.index('"\U0001F50D"')
    entry_pos = source.index("self.category_combo = ttk.Entry(")
    assert icon_pos < entry_pos, (
        "the search icon label must be created before/beside the "
        "category entry, not standalone or after it")
