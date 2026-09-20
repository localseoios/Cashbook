"""Regression test for issue #493: view/import_frame.py had a "Field
Mapping" notebook tab that was added with state="disabled" and never
enabled or selected anywhere, making its template dropdown and
apply_template_mappings unreachable. apply_template_mappings also
referenced self.field_mappings, which was never initialized on any live
path, so *if* the tab had ever become reachable it would have crashed
with AttributeError.

Root cause was dead code, not a live bug - the whole cluster (tab,
dropdown, self.bank_template_manager/bank_templates/mapping/
selected_template_id/mapping_frame/template_var/template_combo, and the
three methods that built/drove it) was removed rather than patched.
"""
import inspect

import view.import_frame as import_frame_module
from view.import_frame import ImportFrame


def test_dead_field_mapping_tab_fully_removed():
    source = inspect.getsource(ImportFrame)
    assert "Field Mapping" not in source
    assert "field_mappings" not in source
    assert "apply_template_mappings" not in source
    assert "on_template_selected" not in source
    assert "load_bank_templates" not in source
    assert "create_mapping_tab" not in source
    assert "bank_template_manager" not in source


def test_bank_format_template_import_removed_with_its_only_use():
    module_source = inspect.getsource(import_frame_module)
    assert "BankFormatTemplate" not in module_source
