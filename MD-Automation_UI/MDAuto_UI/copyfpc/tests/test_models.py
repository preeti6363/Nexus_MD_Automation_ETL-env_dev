import pytest
from copyfpc.models import CopyFpcItem

@pytest.fixture
def copy_fpc_item(db):
    return CopyFpcItem.objects.create(
        title="Test Item 1",
        department="Testing",
        change_request="CR123",
        new_fpp_gcas="GCAS001",
        new_fpp_revision="001",
        new_fpp_final_status="P",
        is_new_fpp_in_controlled_release=True,
        old_fpp_gcas="GCAS002",
        old_fpp_revision="002",
        is_old_fpp_in_controlled_release=True,
        category="Test Category",
        created_by="testuser@example.com",
        status="New",
        details="Some test details"
    )

def test_copy_fpc_item_creation(copy_fpc_item):
    """Test the CopyFpcItem model creation."""
    assert copy_fpc_item.created_by == "testuser@example.com"
    assert copy_fpc_item.status == "New"

def test_str_method(copy_fpc_item):
    """Test the __str__ method of the CopyFpcItem model."""
    expected_object_name = f"CopyFPC item {copy_fpc_item.id}: {copy_fpc_item.old_fpp_gcas} -> {copy_fpc_item.new_fpp_gcas}"
    assert str(copy_fpc_item) == expected_object_name
