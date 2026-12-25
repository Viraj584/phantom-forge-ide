"""Deep C17 Systems & OS Engineering curriculum chapters (Modules 11-20)."""

from .ch11_12 import lessons as _ch11_12
from .ch13_14 import lessons as _ch13_14
from .ch15_16 import lessons as _ch15_16
from .ch17_18 import lessons as _ch17_18
from .ch19_20 import lessons as _ch19_20


def lessons():
    return (
        _ch11_12()
        + _ch13_14()
        + _ch15_16()
        + _ch17_18()
        + _ch19_20()
    )
