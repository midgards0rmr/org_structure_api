from drf_spectacular.utils import extend_schema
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


class DepartmentViewSet(viewsets.GenericViewSet):
    """
    ViewSet для работы с организационной структурой.

    Поддерживает:
    - создание подразделений;
    - создание сотрудников внутри подразделения;
    - получение подразделения с сотрудниками и дочерним деревом;
    - частичное обновление подразделения;
    - удаление подразделения в режимах cascade и reassign.
    """

    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    lookup_field = "id"

    @extend_schema(
        summary="Создать подразделение",
        request=DepartmentCreateSerializer,
        responses={201: DepartmentBaseSerializer},
    )
    def create(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        """
        Создать подразделение.

        Body:
        - name: название подразделения, обязательное поле;
        - parent_id: id родительского подразделения, опционально.

        Response:
        - созданное подразделение.
        """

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

    @extend_schema(
        summary="Создать сотрудника в подразделении",
        request=EmployeeCreateSerializer,
        responses={201: EmployeeSerializer},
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
        """
        Создать сотрудника в подразделении.

        Path params:
        - id: id подразделения.

        Body:
        - full_name: ФИО сотрудника, обязательное поле;
        - position: должность сотрудника, обязательное поле;
        - hired_at: дата найма, опционально.

        Response:
        - созданный сотрудник.

        Если подразделение не найдено, возвращается 404.
        """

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

    @extend_schema(
        summary="Получить подразделение",
        parameters=[DepartmentRetrieveQuerySerializer],
        responses={200: DepartmentSerializer},
    )
    def retrieve(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        """
        Получить подразделение с сотрудниками и дочерним деревом.

        Path params:
        - id: id подразделения.

        Query params:
        - depth: глубина вложенных подразделений, по умолчанию 1, максимум 5;
        - include_employees: включать ли сотрудников в ответ, по умолчанию true.

        Response:
        - подразделение;
        - сотрудники подразделения, если include_employees=true;
        - дочерние подразделения до указанной глубины.
        """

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

    @extend_schema(
        summary="Обновить подразделение",
        request=DepartmentUpdateSerializer,
        responses={
            200: DepartmentBaseSerializer,
        },
    )
    def partial_update(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        """
        Частично обновить подразделение.

        Path params:
        - id: id подразделения.

        Body:
        - name: новое название подразделения, опционально;
        - parent_id: новый родитель подразделения, опционально.

        Response:
        - обновлённое подразделение.

        Ограничения:
        - нельзя сделать подразделение родителем самого себя;
        - нельзя переместить подразделение внутрь собственного поддерева;
        - в пределах одного родителя названия подразделений должны быть уникальны.
        """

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

    @extend_schema(
        summary="Удалить подразделение",
        parameters=[DepartmentDeleteQuerySerializer],
        responses={204: None},
    )
    def destroy(
        self,
        request: Request,
        *args: object,
        **kwargs: object,
    ) -> Response:
        """
        Удалить подразделение.

        Path params:
        - id: id подразделения.

        Query params:
        - mode: режим удаления, cascade или reassign;
        - reassign_to_department_id: id подразделения для переноса,
          обязателен при mode=reassign.

        Режимы удаления:
        - cascade: удалить подразделение, сотрудников и дочерние подразделения;
        - reassign: удалить подразделение, перенести сотрудников и дочерние
          подразделения в reassign_to_department_id.

        Response:
        - 204 No Content.
        """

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
