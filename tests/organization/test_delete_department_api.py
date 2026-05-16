from django.test import TestCase
from django.urls import reverse
from mixer.backend.django import mixer
from rest_framework import status
from rest_framework.test import APIClient

from org_structure_api.organization.enums import DepartmentDeleteMode
from org_structure_api.organization.models import Department, Employee


class DeleteDepartmentAPITestCase(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()

        self.department_1 = mixer.blend(
            Department,
            name="department-1",
            parent=None,
        )
        self.department_2 = mixer.blend(
            Department,
            name="department-2",
            parent=self.department_1,
        )
        self.department_3 = mixer.blend(
            Department,
            name="department-3",
            parent=self.department_1,
        )
        self.department_4 = mixer.blend(
            Department,
            name="department-4",
            parent=self.department_2,
        )
        self.department_5 = mixer.blend(
            Department,
            name="department-5",
            parent=None,
        )

        self.employee_1 = mixer.blend(
            Employee,
            full_name="employee-1",
            position="position-1",
            department=self.department_1,
        )
        self.employee_2 = mixer.blend(
            Employee,
            full_name="employee-2",
            position="position-2",
            department=self.department_2,
        )
        self.employee_3 = mixer.blend(
            Employee,
            full_name="employee-3",
            position="position-3",
            department=self.department_4,
        )
        self.employee_4 = mixer.blend(
            Employee,
            full_name="employee-4",
            position="position-4",
            department=self.department_5,
        )

    def test_delete_cascade(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.CASCADE.value}"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(Department.objects.filter(id=self.department_2.id).exists())
        self.assertFalse(Department.objects.filter(id=self.department_4.id).exists())

        self.assertFalse(Employee.objects.filter(id=self.employee_2.id).exists())
        self.assertFalse(Employee.objects.filter(id=self.employee_3.id).exists())

        self.assertTrue(Department.objects.filter(id=self.department_1.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_3.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_5.id).exists())
        self.assertTrue(Employee.objects.filter(id=self.employee_1.id).exists())
        self.assertTrue(Employee.objects.filter(id=self.employee_4.id).exists())

    def test_delete_reassign(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.REASSIGN.value}"
            f"&reassign_to_department_id={self.department_5.id}"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(Department.objects.filter(id=self.department_2.id).exists())

        self.department_4.refresh_from_db()
        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()

        self.assertEqual(self.department_4.parent, self.department_5)
        self.assertEqual(self.employee_2.department, self.department_5)
        self.assertEqual(self.employee_3.department, self.department_4)

        self.assertTrue(Department.objects.filter(id=self.department_1.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_3.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_5.id).exists())

    def test_delete_reassign_without_target(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.REASSIGN.value}"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reassign_to_department_id", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_cascade_with_target(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.CASCADE.value}"
            f"&reassign_to_department_id={self.department_5.id}"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reassign_to_department_id", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_without_mode(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("mode", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_unsupported_mode(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(f"{url}?mode=invalid")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("mode", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_reassign_invalid_target(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.REASSIGN.value}"
            "&reassign_to_department_id=999"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reassign_to_department_id", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_reassign_to_self(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.REASSIGN.value}"
            f"&reassign_to_department_id={self.department_2.id}"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reassign_to_department_id", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_reassign_to_descendant(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.REASSIGN.value}"
            f"&reassign_to_department_id={self.department_4.id}"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reassign_to_department_id", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_reassign_child_name_conflict(self) -> None:
        mixer.blend(
            Department,
            name="department-4",
            parent=self.department_5,
        )

        url = reverse(
            "departments-detail",
            kwargs={"id": self.department_2.id},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.REASSIGN.value}"
            f"&reassign_to_department_id={self.department_5.id}"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reassign_to_department_id", response.data)

        self.assertTrue(Department.objects.filter(id=self.department_2.id).exists())
        self.assertTrue(Department.objects.filter(id=self.department_4.id).exists())

        self.employee_2.refresh_from_db()
        self.employee_3.refresh_from_db()
        self.department_4.refresh_from_db()

        self.assertEqual(self.employee_2.department, self.department_2)
        self.assertEqual(self.employee_3.department, self.department_4)
        self.assertEqual(self.department_4.parent, self.department_2)

    def test_delete_not_found(self) -> None:
        url = reverse(
            "departments-detail",
            kwargs={"id": 999},
        )

        response = self.client.delete(
            f"{url}?mode={DepartmentDeleteMode.CASCADE.value}"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
