"""Regression test for company card hover interactions (issue #432).

add_card_interactions() was fully built (hover-highlight binder) but
create_company_cards() never called it, so card hover effects were dead
code. Wired it into the per-card loop.

While wiring it up, found on_leave() restored a hardcoded borderwidth=2
regardless of the card's actual original borderwidth (created with
borderwidth=1 in create_company_cards) - fixed to capture and restore
the real original value, same as it already did for `relief`.

ClientFrame is a tkinter widget impractical to construct in full here,
so add_card_interactions is exercised directly against a minimal fake
widget exposing just the API it calls (cget/configure/bind/unbind/
winfo_children), matching this test suite's established pattern for
view-layer tests that don't need real widget rendering.
"""

import pytest

from view.client_frame import ClientFrame


class _FakeCardFrame:
    def __init__(self, relief="solid", borderwidth=1):
        self._props = {"relief": relief, "borderwidth": borderwidth}
        self._bindings = {}

    def cget(self, key):
        return self._props[key]

    def configure(self, **kwargs):
        self._props.update(kwargs)

    def bind(self, sequence, callback):
        self._bindings[sequence] = callback

    def unbind(self, sequence):
        self._bindings.pop(sequence, None)

    def winfo_children(self):
        return []


@pytest.mark.unit
class TestAddCardInteractionsWiring:
    def test_hover_restores_original_borderwidth_not_hardcoded_value(self):
        frame = ClientFrame.__new__(ClientFrame)
        card = _FakeCardFrame(relief="solid", borderwidth=1)

        ClientFrame.add_card_interactions(frame, card, {"name": "Test Co"})

        card._bindings["<Enter>"](None)
        assert card.cget("borderwidth") == 3

        card._bindings["<Leave>"](None)
        assert card.cget("borderwidth") == 1
        assert card.cget("relief") == "solid"

    def test_open_company_legacy_stub_removed(self):
        assert not hasattr(ClientFrame, "open_company")
