from django.test import TestCase
from django.urls import reverse
from mixer.backend.django import mixer
from rest_framework import status
from rest_framework.test import APIClient

from org_structure_api.organization.models import Department


class UpdateDepartmentAPITestCase(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()

    def test_update_invalid_parent(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": 999,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_id", response.data)

        department.refresh_from_db()

        self.assertIsNone(department.parent)

    def test_update_not_found(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": 999},
        )

        response = self.client.patch(
            url,
            data={
                "name": "department-updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_name(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "department-updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-updated")
        self.assertEqual(response.data["id"], department.id)
        self.assertEqual(response.data["name"], "department-updated")
        self.assertIsNone(response.data["parent_id"])
        self.assertIn("created_at", response.data)

    def test_update_name_trimmed(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "  department-updated  ",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-updated")
        self.assertEqual(response.data["name"], "department-updated")

    def test_update_empty_name(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-1")

    def test_update_blank_name(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "   ",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-1")

    def test_update_name_too_long(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "a" * 201,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-1")

    def test_update_name_duplicate_same_parent(self) -> None:
        parent = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )
        mixer.blend(
            Department,
            name="department-2",
            parent=parent,
        )
        department = mixer.blend(
            Department,
            name="department-3",
            parent=parent,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "department-2",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-3")
        self.assertEqual(department.parent, parent)

    def test_update_name_duplicate_different_parent(self) -> None:
        first_parent = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )
        second_parent = mixer.blend(
            Department,
            name="department-2",
            parent=None,
        )

        mixer.blend(
            Department,
            name="department-3",
            parent=first_parent,
        )
        department = mixer.blend(
            Department,
            name="department-4",
            parent=second_parent,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "name": "department-3",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-3")
        self.assertEqual(department.parent, second_parent)
        self.assertEqual(response.data["name"], "department-3")

    def test_update_without_request_body(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        department.refresh_from_db()

        self.assertEqual(department.name, "department-1")
        self.assertIsNone(department.parent)

    def test_update_parent(self) -> None:
        old_parent = mixer.blend(Department, name="department-1")
        new_parent = mixer.blend(Department, name="department-2")
        department = mixer.blend(
            Department,
            name="department-3",
            parent=old_parent,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": new_parent.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department.refresh_from_db()

        self.assertEqual(department.parent, new_parent)
        self.assertEqual(response.data["id"], department.id)
        self.assertEqual(response.data["parent_id"], new_parent.id)

    def test_update_parent_to_null(self) -> None:
        parent = mixer.blend(Department, name="department-1")
        department = mixer.blend(
            Department,
            name="department-2",
            parent=parent,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": None,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department.refresh_from_db()

        self.assertIsNone(department.parent)
        self.assertIsNone(response.data["parent_id"])

    def test_update_parent_to_null_no_duplicate_name(self) -> None:
        parent = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )
        department = mixer.blend(
            Department,
            name="department-2",
            parent=parent,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": None,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department.refresh_from_db()

        self.assertIsNone(department.parent)
        self.assertEqual(department.name, "department-2")
        self.assertIsNone(response.data["parent_id"])

    def test_update_parent_to_null_duplicate_name(self) -> None:
        mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        parent = mixer.blend(
            Department,
            name="department-2",
            parent=None,
        )
        department = mixer.blend(
            Department,
            name="department-1",
            parent=parent,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": None,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        department.refresh_from_db()

        self.assertEqual(department.parent, parent)

    def test_update_parent_to_self(self) -> None:
        department = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": department.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_id", response.data)

        department.refresh_from_db()

        self.assertIsNone(department.parent)

    def test_update_parent_to_descendant(self) -> None:
        department_1 = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )
        department_2 = mixer.blend(
            Department,
            name="department-2",
            parent=department_1,
        )
        department_3 = mixer.blend(
            Department,
            name="department-3",
            parent=department_2,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": department_1.id},
        )

        response = self.client.patch(
            url,
            data={
                "parent_id": department_3.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_id", response.data)

        department_1.refresh_from_db()
        department_2.refresh_from_db()
        department_3.refresh_from_db()

        self.assertIsNone(department_1.parent)
        self.assertEqual(department_2.parent, department_1)
        self.assertEqual(department_3.parent, department_2)
