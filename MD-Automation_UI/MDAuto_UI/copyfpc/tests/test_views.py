import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from copyfpc.models import CopyFpcItem
from django.core.files import File
from django.contrib.auth.models import User

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def create_copy_fpc_items(db):
    items = [
        CopyFpcItem.objects.create(
            title="Test Item 1",
            department="Testing",
            change_request="CR123",
            new_fpp_gcas="GCAS001",
            new_fpp_revision="001",
            new_fpp_final_status="P",
            is_new_fpp_in_controlled_release=True,
            old_fpp_gcas="GCAS002",
            old_fpp_revision="002",
            old_fpp_nexus_product_version="1",
            is_old_fpp_in_controlled_release=True,
            category="Test Category",
            created_by="testuser@example.com",
            status="New",
            details="Some test details"
        ),
        CopyFpcItem.objects.create(
            title="Test Item 2",
            department="Testing",
            change_request="CR123",
            new_fpp_gcas="GCAS002",
            new_fpp_revision="001",
            new_fpp_final_status="C",
            is_new_fpp_in_controlled_release=True,
            old_fpp_gcas="GCAS003",
            old_fpp_revision="002",
            old_fpp_nexus_product_version="1",
            is_old_fpp_in_controlled_release=True,
            category="Test Category",
            created_by="testuser@example.com",
            status="New",
            details="Some test details"
        ),
    ]
    return items

def test_get_all_items(api_client, create_copy_fpc_items):
    url = reverse('items')
    print(url)
    response = api_client.get(url)
    assert response.status_code == 200
    assert len(response.data) == len(create_copy_fpc_items)

def test_get_item_by_id(api_client, create_copy_fpc_items):
    item = create_copy_fpc_items[0]
    url = f"{reverse('items')}?id={item.id}"
    response = api_client.get(url)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['id'] == item.id

def test_get_item_by_filename(api_client, create_copy_fpc_items):
    user = User.objects.create_user('testuser', 'testuser@example.com', 'password')
    api_client.login(username='testuser', password='password')
    item = create_copy_fpc_items[0]
    url = f"{reverse('items')}?filename={item.filename}"
    response = api_client.get(url)
    assert response.status_code == 200
    assert len(response.data) == 2
    assert response.data[0]['filename'] == item.filename

def test_create_item(api_client, create_copy_fpc_items):
    user = User.objects.create_user('testuser', 'testuser@example.com', 'password')
    api_client.login(username='testuser', password='password')
    url = reverse('items')
    data = {
        "title": "Test Item 2",
        "department": "Testing",
        "change_request": "CR123",
        "new_fpp_gcas": "GCAS002",
        "new_fpp_revision": "001",
        "new_fpp_final_status": "C",
        "is_new_fpp_in_controlled_release": True,
        "old_fpp_gcas": "GCAS003",
        "old_fpp_revision": "002",
        "is_old_fpp_in_controlled_release": True,
        "category": "Test Category",
        "created_by": "testuser@example.com",
        "status": "New",
    }
    response = api_client.post(url, data)
    assert response.status_code == 201
    assert 'id' in response.data
    assert CopyFpcItem.objects.filter(id=3).exists()

@pytest.mark.parametrize(
        "file_name, result", (
            ('copy_fpc_input_success.xlsx', True),
            ('copy_fpc_input.xlsx', False)
        )
)
def test_successful_file_upload(api_client, create_copy_fpc_items, file_name, result):
    from django.contrib.auth.models import User
    user = User.objects.create_user('testuser', 'testuser@example.com', 'password')
    api_client.login(username='testuser', password='password')
    url = reverse('upload')
    file_path = f'copyfpc/tests/{file_name}'
    with open(file_path, 'rb') as fp:
        uploaded_file = File(fp, name=file_name)
        data = {
            'file': uploaded_file,
            'department': 'Engineering',
            'change_request': 'CR123',
            'user_id': 'user_001'
        }
        response = api_client.post(url, data, format='multipart')

    assert response.status_code == 200
    assert CopyFpcItem.objects.filter(id=3).exists() == result