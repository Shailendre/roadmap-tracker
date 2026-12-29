"""Shared API field types."""

from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

# Money is Decimal inside the app (exact ledger maths) and a JSON number on the wire,
# as the contract says. Pydantic would otherwise send Decimal as a string.
Usd = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
