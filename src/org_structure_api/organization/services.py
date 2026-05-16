import logging
from datetime import date

from django.db import transaction
from rest_framework.exceptions import ValidationError

from .enums import DepartmentDeleteMode
from .models import Department, Employee

logger = logging.getLogger(__name__)


def validate_department_name_unique(
    *,
    name: str,
    parent: Department | None,
    exclude_department: Department | None = None,
) -> None:
    queryset = Department.objects.filter(
        name=name,
        parent=parent,
    )

    if exclude_department is not None:
        queryset = queryset.exclude(id=exclude_department.id)

    if queryset.exists():
        raise ValidationError(
            {"name": "Department with this name already exists in this parent."}
        )


def create_department(
    *,
    name: str,
    parent: Department | None = None,
) -> Department:
    validate_department_name_unique(
        name=name,
        parent=parent,
    )

    department = Department.objects.create(
        name=name,
        parent=parent,
    )

    logger.info(
        "Department created: id=%s, name=%s, parent_id=%s",
        department.id,
        department.name,
        department.parent_id,
    )

    return department


def validate_target_not_in_department_subtree(
    *,
    department: Department,
    target_department: Department | None,
    field_name: str,
) -> None:
    if target_department is None:
        return

    current_department: Department | None = target_department

    while current_department is not None:
        if current_department.id == department.id:
            raise ValidationError(
                {
                    field_name: (
                        "Target department cannot be the department itself "
                        "or one of its descendants."
                    )
                }
            )

        current_department = current_department.parent


def update_department(
    *,
    department: Department,
    name: str | None = None,
    parent: Department | None = None,
    parent_provided: bool = False,
) -> Department:
    next_name = name if name is not None else department.name
    next_parent = parent if parent_provided else department.parent

    if parent_provided:
        validate_target_not_in_department_subtree(
            department=department,
            target_department=parent,
            field_name="parent_id",
        )

    validate_department_name_unique(
        name=next_name,
        parent=next_parent,
        exclude_department=department,
    )

    update_fields: list[str] = []

    if name is not None:
        department.name = name
        update_fields.append("name")

    if parent_provided:
        department.parent = parent
        update_fields.append("parent")

    if update_fields:
        department.save(update_fields=update_fields)

        logger.info(
            "Department updated: id=%s, updated_fields=%s",
            department.id,
            update_fields,
        )

    return department


def delete_department(
    *,
    department: Department,
    mode: DepartmentDeleteMode,
    reassign_to_department: Department | None = None,
) -> None:
    if mode == DepartmentDeleteMode.CASCADE:
        with transaction.atomic():
            department.delete()

        logger.info(
            "Department deleted with cascade: id=%s",
            department.id,
        )

        return

    if reassign_to_department is None:
        raise ValidationError(
            {
                "reassign_to_department_id": (
                    "This field is required when mode=reassign."
                )
            }
        )

    validate_target_not_in_department_subtree(
        department=department,
        target_department=reassign_to_department,
        field_name="reassign_to_department_id",
    )

    child_department_names = list(department.children.values_list("name", flat=True))

    conflicting_child_names = list(
        Department.objects.filter(
            parent=reassign_to_department,
            name__in=child_department_names,
        )
        .values_list("name", flat=True)
        .distinct()
    )

    if conflicting_child_names:
        raise ValidationError(
            {
                "reassign_to_department_id": (
                    "Target department already has child departments "
                    f"with these names: {', '.join(conflicting_child_names)}."
                )
            }
        )

    with transaction.atomic():
        department.employees.update(
            department=reassign_to_department,
        )

        department.children.update(
            parent=reassign_to_department,
        )

        department.delete()

    logger.info(
        "Department deleted with reassign: id=%s, reassign_to_department_id=%s",
        department.id,
        reassign_to_department.id,
    )


def create_employee_in_department(
    *,
    department: Department,
    full_name: str,
    position: str,
    hired_at: date | None = None,
) -> Employee:
    employee = Employee.objects.create(
        department=department,
        full_name=full_name,
        position=position,
        hired_at=hired_at,
    )

    logger.info(
        "Employee created: id=%s, department_id=%s",
        employee.id,
        department.id,
    )

    return employee
