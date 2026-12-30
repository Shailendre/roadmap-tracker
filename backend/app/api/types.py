"""Shared API field types."""

import re
from datetime import time
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BeforeValidator, PlainSerializer

# Money is Decimal inside the app (exact ledger maths) and a JSON number on the wire,
# as the contract says. Pydantic would otherwise send Decimal as a string.
Usd = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


_HHMM = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _parse_hhmm(value: Any) -> Any:
    if isinstance(value, time):
        return value
    if not isinstance(value, str) or not (m := _HHMM.match(value)):
        raise ValueError("use 24-hour HH:MM, e.g. 07:30")
    return time(int(m.group(1)), int(m.group(2)))


# A local wall time on the wire: "HH:MM" exactly (constitution VI: zone kept separately).
LocalTime = Annotated[
    time,
    BeforeValidator(_parse_hhmm),
    PlainSerializer(lambda t: t.strftime("%H:%M"), return_type=str, when_used="json"),
]
