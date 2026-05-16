from django.test import TestCase
from django.urls import reverse
from mixer.backend.django import mixer
from rest_framework import status
from rest_framework.test import APIClient

from org_structure_api.organization.models import Department, Employee


class CreateEmployeeAPITestCase(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()

    def test_create_employee(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "position-1",
                "hired_at": "2024-01-01",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        employee = Employee.objects.get()

        self.assertEqual(employee.full_name, "employee-1")
        self.assertEqual(employee.position, "position-1")
        self.assertEqual(str(employee.hired_at), "2024-01-01")
        self.assertEqual(employee.department, department)

        self.assertEqual(response.data["id"], employee.id)
        self.assertEqual(response.data["full_name"], "employee-1")
        self.assertEqual(response.data["position"], "position-1")
        self.assertEqual(response.data["hired_at"], "2024-01-01")
        self.assertEqual(response.data["department_id"], department.id)
        self.assertIn("created_at", response.data)

    def test_create_employee_without_hired_at(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "position-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        employee = Employee.objects.get()

        self.assertEqual(employee.full_name, "employee-1")
        self.assertEqual(employee.position, "position-1")
        self.assertIsNone(employee.hired_at)
        self.assertEqual(employee.department, department)

        self.assertIsNone(response.data["hired_at"])
        self.assertEqual(response.data["department_id"], department.id)

    def test_create_employee_invalid_hired_at(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "position-1",
                "hired_at": "invalid-date",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("hired_at", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_department_not_found(self) -> None:
        url = reverse(
            "departments-create-employee",
            kwargs={"id": 999},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "position-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_empty_full_name(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "",
                "position": "position-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("full_name", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_blank_full_name(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "   ",
                "position": "position-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("full_name", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_full_name_too_long(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "a" * 201,
                "position": "position-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("full_name", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_empty_position(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("position", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_blank_position(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "   ",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("position", response.data)
        self.assertEqual(Employee.objects.count(), 0)

    def test_create_employee_position_too_long(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
        )

        url = reverse(
            "departments-create-employee",
            kwargs={"id": department.id},
        )

        response = self.client.post(
            url,
            data={
                "full_name": "employee-1",
                "position": "a" * 201,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("position", response.data)
        self.assertEqual(Employee.objects.count(), 0)
