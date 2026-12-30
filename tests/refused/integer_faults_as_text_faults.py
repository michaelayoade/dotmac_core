from dotmac_core.fields import Rejected
from dotmac_core.integer_field import IntegerFault
from dotmac_core.text_field import TextFault


def mixed(outcome: Rejected[IntegerFault]) -> Rejected[TextFault]:
    return outcome  # expect-mypy: return-value expect-pyright: reportReturnType
