from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models import Q


class Department(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(
        max_length=200,
        validators=[MinLengthValidator(1)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="department_name_not_empty",
            ),
            models.CheckConstraint(
                condition=~models.Q(parent_id=models.F("id")),
                name="department_parent_not_self",
            ),
            models.UniqueConstraint(
                fields=["parent", "name"],
                condition=Q(parent__isnull=False),
                name="unique_department_name_per_parent",
            ),
            models.UniqueConstraint(
                fields=["name"],
                condition=Q(parent__isnull=True),
                name="unique_root_department_name",
            ),
        ]

    def __str__(self):
        return self.name


class Employee(models.Model):
    id = models.AutoField(primary_key=True)
    full_name = models.CharField(
        max_length=200,
        validators=[MinLengthValidator(1)],
    )
    position = models.CharField(
        max_length=200,
        validators=[MinLengthValidator(1)],
    )
    hired_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="employees",
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(full_name=""),
                name="employee_full_name_not_empty",
            ),
            models.CheckConstraint(
                condition=~models.Q(position=""),
                name="employee_position_not_empty",
            ),
        ]

    def __str__(self):
        return self.full_name
