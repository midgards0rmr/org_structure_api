from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .enums import DepartmentDeleteMode
from .models import Department, Employee


class DepartmentBaseSerializer(serializers.ModelSerializer):
    parent_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Department
        fields = (
            "id",
            "name",
            "parent_id",
            "created_at",
        )


class DepartmentCreateSerializer(serializers.Serializer):
    name = serializers.CharField(
        min_length=1,
        max_length=200,
        trim_whitespace=True,
    )
    parent_id = serializers.PrimaryKeyRelatedField(
        source="parent",
        queryset=Department.objects.all(),
        required=False,
        allow_null=True,
    )


class EmployeeSerializer(serializers.ModelSerializer):
    department_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Employee
        fields = (
            "id",
            "full_name",
            "position",
            "hired_at",
            "created_at",
            "department_id",
        )


class EmployeeCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        min_length=1,
        max_length=200,
        trim_whitespace=True,
    )
    position = serializers.CharField(
        min_length=1,
        max_length=200,
        trim_whitespace=True,
    )
    hired_at = serializers.DateField(
        required=False,
        allow_null=True,
    )


class DepartmentRetrieveQuerySerializer(serializers.Serializer):
    depth = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1,
        max_value=5,
    )
    include_employees = serializers.BooleanField(
        required=False,
        default=True,
    )


class DepartmentSerializer(serializers.ModelSerializer):
    parent_id = serializers.IntegerField(read_only=True)
    employees = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = (
            "id",
            "name",
            "parent_id",
            "created_at",
            "employees",
            "children",
        )

    @extend_schema_field(EmployeeSerializer(many=True))
    def get_employees(self, obj: Department) -> list[dict[str, object]]:
        include_employees = self.context.get("include_employees", True)

        if not include_employees:
            return []

        serializer = EmployeeSerializer(
            obj.employees.all().order_by("full_name", "id"),
            many=True,
            context=self.context,
        )

        return [dict(item) for item in serializer.data]

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_children(self, obj: Department) -> list[dict[str, object]]:
        current_depth = int(self.context.get("current_depth", 0))
        max_depth = int(self.context.get("depth", 1))

        if current_depth >= max_depth:
            return []

        serializer = DepartmentSerializer(
            obj.children.all(),
            many=True,
            context={
                **self.context,
                "current_depth": current_depth + 1,
            },
        )

        return [dict(item) for item in serializer.data]


class DepartmentUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(
        min_length=1,
        max_length=200,
        trim_whitespace=True,
        required=False,
    )
    parent_id = serializers.PrimaryKeyRelatedField(
        source="parent",
        queryset=Department.objects.all(),
        required=False,
        allow_null=True,
    )

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        if not attrs:
            raise serializers.ValidationError(
                "At least one field must be provided: name or parent_id."
            )

        return attrs


class DepartmentDeleteQuerySerializer(serializers.Serializer):
    mode = serializers.ChoiceField(
        choices=DepartmentDeleteMode.values(),
        error_messages={
            "required": (
                "Mode is required. Supported values: "
                f"{', '.join(DepartmentDeleteMode.values())}."
            ),
            "invalid_choice": (
                "Unsupported mode. Supported values: "
                f"{', '.join(DepartmentDeleteMode.values())}."
            ),
        },
    )
    reassign_to_department_id = serializers.PrimaryKeyRelatedField(
        source="reassign_to_department",
        queryset=Department.objects.all(),
        required=False,
    )

    def validate_mode(self, value: str) -> DepartmentDeleteMode:
        return DepartmentDeleteMode(value)

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        mode = attrs.get("mode")
        reassign_to_department = attrs.get("reassign_to_department")

        if mode == DepartmentDeleteMode.REASSIGN and reassign_to_department is None:
            raise serializers.ValidationError(
                {
                    "reassign_to_department_id": (
                        "This field is required when mode=reassign."
                    )
                }
            )

        if mode == DepartmentDeleteMode.CASCADE and reassign_to_department is not None:
            raise serializers.ValidationError(
                {
                    "reassign_to_department_id": (
                        "This field is allowed only when mode=reassign."
                    )
                }
            )

        return attrs
