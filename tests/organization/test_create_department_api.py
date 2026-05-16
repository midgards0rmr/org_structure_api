from django.test import TestCase
from django.urls import reverse
from mixer.backend.django import mixer
from rest_framework import status
from rest_framework.test import APIClient

from org_structure_api.organization.models import Department


class CreateDepartmentAPITestCase(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.url = reverse("departments-list")

    def test_create_root_department(self) -> None:
        response = self.client.post(
            self.url,
            data={
                "name": "department-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        department = Department.objects.get()

        self.assertEqual(department.name, "department-1")
        self.assertIsNone(department.parent)

        self.assertEqual(response.data["id"], department.id)
        self.assertEqual(response.data["name"], "department-1")
        self.assertIsNone(response.data["parent_id"])
        self.assertIn("created_at", response.data)

    def test_create_without_request_body(self) -> None:
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
        self.assertEqual(Department.objects.count(), 0)

    def test_create_empty_name(self) -> None:
        response = self.client.post(
            self.url,
            data={
                "name": "",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
        self.assertEqual(Department.objects.count(), 0)

    def test_create_blank_name(self) -> None:
        response = self.client.post(
            self.url,
            data={
                "name": "   ",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
        self.assertEqual(Department.objects.count(), 0)

    def test_create_name_trimmed(self) -> None:
        response = self.client.post(
            self.url,
            data={
                "name": "  department-1  ",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        department = Department.objects.get()

        self.assertEqual(department.name, "department-1")
        self.assertEqual(response.data["name"], "department-1")

    def test_create_name_too_long(self) -> None:
        response = self.client.post(
            self.url,
            data={
                "name": "a" * 201,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
        self.assertEqual(Department.objects.count(), 0)

    def test_create_child_department(self) -> None:
        parent = mixer.blend(
            Department,
            parent=None,
        )

        response = self.client.post(
            self.url,
            data={
                "name": "department-1",
                "parent_id": parent.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        department = Department.objects.get(name="department-1")

        self.assertEqual(department.parent, parent)

        self.assertEqual(response.data["id"], department.id)
        self.assertEqual(response.data["name"], "department-1")
        self.assertEqual(response.data["parent_id"], parent.id)
        self.assertIn("created_at", response.data)

    def test_create_with_invalid_parent(self) -> None:
        response = self.client.post(
            self.url,
            data={
                "name": "department-1",
                "parent_id": 999,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_id", response.data)
        self.assertEqual(Department.objects.count(), 0)

    def test_create_duplicate_name_same_parent(self) -> None:
        parent = mixer.blend(
            Department,
            parent=None,
        )
        mixer.blend(
            Department,
            name="department-1",
            parent=parent,
        )

        response = self.client.post(
            self.url,
            data={
                "name": "department-1",
                "parent_id": parent.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        self.assertEqual(
            Department.objects.filter(
                name="department-1",
                parent=parent,
            ).count(),
            1,
        )

    def test_create_same_name_different_parent(self) -> None:
        first_parent = mixer.blend(Department)
        second_parent = mixer.blend(Department)

        mixer.blend(
            Department,
            name="department-1",
            parent=first_parent,
        )

        response = self.client.post(
            self.url,
            data={
                "name": "department-1",
                "parent_id": second_parent.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Department.objects.filter(name="department-1").count(),
            2,
        )

        department = Department.objects.get(
            name="department-1",
            parent=second_parent,
        )

        self.assertEqual(response.data["id"], department.id)
        self.assertEqual(response.data["parent_id"], second_parent.id)

    def test_create_duplicate_root_name(self) -> None:
        mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        response = self.client.post(
            self.url,
            data={
                "name": "department-1",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        self.assertEqual(
            Department.objects.filter(
                name="department-1",
                parent=None,
            ).count(),
            1,
        )
