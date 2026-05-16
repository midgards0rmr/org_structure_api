from django.test import TestCase
from django.urls import reverse
from mixer.backend.django import mixer
from rest_framework import status
from rest_framework.test import APIClient

from org_structure_api.organization.models import Department, Employee


class RetrieveDepartmentAPITestCase(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.department_1 = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )
        cls.department_2 = mixer.blend(
            Department,
            name="department-2",
            parent=cls.department_1,
        )
        cls.department_3 = mixer.blend(
            Department,
            name="department-3",
            parent=cls.department_1,
        )
        cls.department_4 = mixer.blend(
            Department,
            name="department-4",
            parent=cls.department_2,
        )
        cls.department_5 = mixer.blend(
            Department,
            name="department-5",
            parent=cls.department_2,
        )
        cls.department_6 = mixer.blend(
            Department,
            name="department-6",
            parent=cls.department_3,
        )

        cls.employee_1 = mixer.blend(
            Employee,
            full_name="employee-1",
            position="position-1",
            department=cls.department_1,
        )
        cls.employee_2 = mixer.blend(
            Employee,
            full_name="employee-2",
            position="position-2",
            department=cls.department_2,
        )
        cls.employee_3 = mixer.blend(
            Employee,
            full_name="employee-3",
            position="position-3",
            department=cls.department_4,
        )
        cls.employee_4 = mixer.blend(
            Employee,
            full_name="employee-4",
            position="position-4",
            department=cls.department_6,
        )

    def setUp(self) -> None:
        self.client = APIClient()

    def test_retrieve_department(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data["id"], self.department_1.id)
        self.assertEqual(response.data["name"], "department-1")
        self.assertIsNone(response.data["parent_id"])
        self.assertIn("created_at", response.data)

        self.assertEqual(len(response.data["employees"]), 1)
        self.assertEqual(response.data["employees"][0]["id"], self.employee_1.id)
        self.assertEqual(response.data["employees"][0]["full_name"], "employee-1")

        self.assertEqual(len(response.data["children"]), 2)

        child_names = [child["name"] for child in response.data["children"]]

        self.assertEqual(
            child_names,
            [
                "department-2",
                "department-3",
            ],
        )

    def test_retrieve_not_found(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": 999},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_retrieve_default_depth(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn("department-2", str(response.data))
        self.assertIn("department-3", str(response.data))

        self.assertNotIn("department-4", str(response.data))
        self.assertNotIn("department-5", str(response.data))
        self.assertNotIn("department-6", str(response.data))

        self.assertEqual(response.data["children"][0]["children"], [])
        self.assertEqual(response.data["children"][1]["children"], [])

    def test_retrieve_depth_2(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(
            url,
            data={
                "depth": 2,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn("department-2", str(response.data))
        self.assertIn("department-3", str(response.data))
        self.assertIn("department-4", str(response.data))
        self.assertIn("department-5", str(response.data))
        self.assertIn("department-6", str(response.data))

    def test_retrieve_includes_nested_employees(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(
            url,
            data={
                "depth": 2,
                "include_employees": True,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn("employee-1", str(response.data))
        self.assertIn("employee-2", str(response.data))
        self.assertIn("employee-3", str(response.data))
        self.assertIn("employee-4", str(response.data))

    def test_retrieve_without_employees(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(
            url,
            data={
                "depth": 2,
                "include_employees": False,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertNotIn("employee-1", str(response.data))
        self.assertNotIn("employee-2", str(response.data))
        self.assertNotIn("employee-3", str(response.data))
        self.assertNotIn("employee-4", str(response.data))

    def test_retrieve_depth_less_than_min(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(
            url,
            data={
                "depth": 0,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("depth", response.data)

    def test_retrieve_depth_greater_than_max(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_1.id},
        )

        response = self.client.get(
            url,
            data={
                "depth": 6,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("depth", response.data)
