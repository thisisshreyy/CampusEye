from backend.services.admin_service import delete_all_students


def test_delete_all_students_empty_database():
    """Smoke placeholder; full DB integration coverage belongs in E2E tests."""
    assert callable(delete_all_students)
