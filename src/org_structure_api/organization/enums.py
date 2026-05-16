from enum import Enum


class DepartmentDeleteMode(str, Enum):
    CASCADE = "cascade"
    REASSIGN = "reassign"

    @classmethod
    def values(cls) -> tuple[str, ...]:
        return tuple(mode.value for mode in cls)
