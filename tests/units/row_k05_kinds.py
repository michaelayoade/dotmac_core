"""K05.1c Kinds: the public calls, by hand from docs/K05.1c-allowed-kinds.md.

The paper writes ``KindWithSettings(code, settings, make)``; the class takes its
second part as ``record``. The table says what the class takes.
"""

from types import SimpleNamespace

from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.integer_field import IntegerField
from dotmac_core.kinds import (
    Kinds,
    KindWithSettings,
    ReadyKind,
    UnknownKind,
    WrongSetting,
)
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.kinds"
#: Each public name and what it has.
MEMBERS = {
    "UnknownKind": {"code"},
    "WrongSetting": {"setting", "rule"},
    "KindFault": set(),
    "Built": set(),
    "Kind": {"code", "settings", "build"},
    "ReadyKind": {"code", "ready", "settings", "build"},
    "KindWithSettings": {"code", "record", "make", "settings", "build"},
    "Kinds": {"kinds", "codes", "build"},
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "UnknownKind": "code",
    "WrongSetting": "setting rule",
    "ReadyKind": "code ready",
    "ReadyKind.build": "given *null",
    "KindWithSettings": "code record make",
    "KindWithSettings.build": "given *null",
    "Kinds": "kinds",
    "Kinds.build": "code settings *null=",
}


def make(said: Record) -> TextField:
    """Make the field of the kind with settings."""
    return gives(TextField, max_length=getattr(said, "most", 1))


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    number = gives(IntegerField, minimum=1)

    def settings() -> type[Record]:
        class Most(Record):
            most: Declared[int] = field(number, default=3)

        return Most

    record = gives(settings)
    ready = gives(TextField, max_length=9)
    plain = gives(ReadyKind, "sample.text", ready)
    chosen = gives(KindWithSettings, "sample.short", record, make)
    return SimpleNamespace(
        record=record,
        ready=ready,
        plain=plain,
        chosen=chosen,
        kinds=gives(Kinds, (plain, chosen)),
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "UnknownKind": (UnknownKind, {"code": "sample.text"}),
        "WrongSetting": (WrongSetting, {"setting": "most", "rule": "is too low"}),
        "ReadyKind": (ReadyKind, {"code": "sample.text", "ready": w.ready}),
        "ReadyKind.build": (w.plain.build, {"given": {}, "null": True}),
        "KindWithSettings": (
            KindWithSettings,
            {"code": "sample.short", "record": w.record, "make": make},
        ),
        "KindWithSettings.build": (
            w.chosen.build,
            {"given": {"most": 2}, "null": True},
        ),
        "Kinds": (Kinds, {"kinds": (w.plain, w.chosen)}),
        "Kinds.build": (
            w.kinds.build,
            {"code": "sample.short", "settings": {"most": 2}, "null": True},
        ),
    }
