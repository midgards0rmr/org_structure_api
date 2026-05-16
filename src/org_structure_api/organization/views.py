from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from .models import Department
from .serializers import (
    DepartmentBaseSerializer,
    DepartmentCreateSerializer,
    DepartmentDeleteQuerySerializer,
    DepartmentRetrieveQuerySerializer,
    DepartmentSerializer,
    DepartmentUpdateSerializer,
    EmployeeCreateSerializer,
    EmployeeSerializer,
)
from .services import (
    create_department,
    create_employee_in_department,
    delete_department,
    update_department,
)


class DepartmentViewSet(
    viewsets.GenericViewSet,
):
    queryset = Department.objects.all()
    lookup_field = "id"

    def create(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        serializer = DepartmentCreateSerializer(
            data=request.data,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)

        department = create_department(
            name=serializer.validated_data["name"],
            parent=serializer.validated_data.get("parent"),
        )

        response_serializer = DepartmentBaseSerializer(
            department,
            context=self.get_serializer_context(),
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="employees",
    )
    def create_employee(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        department = self.get_object()

        serializer = EmployeeCreateSerializer(
            data=request.data,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)

        employee = create_employee_in_department(
            department=department,
            full_name=serializer.validated_data["full_name"],
            position=serializer.validated_data["position"],
            hired_at=serializer.validated_data.get("hired_at"),
        )

        response_serializer = EmployeeSerializer(
            employee,
            context=self.get_serializer_context(),
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )

    def retrieve(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        department = self.get_object()

        query_serializer = DepartmentRetrieveQuerySerializer(
            data=request.query_params,
        )
        query_serializer.is_valid(raise_exception=True)

        response_serializer = DepartmentSerializer(
            department,
            context={
                **self.get_serializer_context(),
                "depth": query_serializer.validated_data["depth"],
                "include_employees": query_serializer.validated_data[
                    "include_employees"
                ],
                "current_depth": 0,
            },
        )

        return Response(response_serializer.data)

    def partial_update(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        department = self.get_object()

        serializer = DepartmentUpdateSerializer(
            data=request.data,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        department = update_department(
            department=department,
            name=validated_data.get("name"),
            parent=validated_data.get("parent"),
            parent_provided="parent" in validated_data,
        )

        response_serializer = DepartmentBaseSerializer(
            department,
            context=self.get_serializer_context(),
        )

        return Response(response_serializer.data)

    def destroy(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        department = self.get_object()

        serializer = DepartmentDeleteQuerySerializer(
            data=request.query_params,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)

        delete_department(
            department=department,
            mode=serializer.validated_data["mode"],
            reassign_to_department=serializer.validated_data.get(
                "reassign_to_department"
            ),
        )

        return Response(status=status.HTTP_204_NO_CONTENT)
