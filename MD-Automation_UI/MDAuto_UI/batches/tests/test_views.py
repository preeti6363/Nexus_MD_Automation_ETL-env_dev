from unittest.mock import MagicMock, patch

import pytest

from batches import views as batches_views
from batches.models import DataSetRun


class _FakeRequest:
    def __init__(self, data):
        self.data = data


def _fake_serializer_class(fake_serializer):
    return MagicMock(return_value=fake_serializer)


@pytest.mark.django_db
def test_batch_create_view_passes_sysuserid_as_createdby():
    fake_serializer = MagicMock()
    fake_serializer.is_valid.return_value = True
    request = _FakeRequest({'user_id': 'TestUser', 'title': 'My Run'})

    with patch.object(
        batches_views, 'get_sysuserid_from_logonname', return_value='ID123'
    ) as get_sysuserid, patch.object(
        batches_views.BatchCreateView, 'serializer_class', _fake_serializer_class(fake_serializer)
    ), patch.object(
        batches_views, 'execute_batch_creation', return_value={'batch_id': 'B-1', 'samples': []}
    ) as execute:
        response = batches_views.BatchCreateView().post(request)

    get_sysuserid.assert_called_once_with('TestUser')
    assert execute.call_args.kwargs['createdby'] == 'ID123'
    assert response.status_code == 201
    # DataSetRun keeps the LOGONNAME for our own filtering/display.
    assert DataSetRun.objects.get().created_by == 'TestUser'


@pytest.mark.django_db
def test_batch_create_view_falls_back_to_logonname_when_sysuserid_missing():
    fake_serializer = MagicMock()
    fake_serializer.is_valid.return_value = True
    request = _FakeRequest({'user_id': 'TestUser', 'title': 'My Run'})

    with patch.object(
        batches_views, 'get_sysuserid_from_logonname', return_value=''
    ), patch.object(
        batches_views.BatchCreateView, 'serializer_class', _fake_serializer_class(fake_serializer)
    ), patch.object(
        batches_views, 'execute_batch_creation', return_value={'batch_id': 'B-1', 'samples': []}
    ) as execute:
        batches_views.BatchCreateView().post(request)

    assert execute.call_args.kwargs['createdby'] == 'TestUser'


def test_batch_create_view_requires_user_id():
    request = _FakeRequest({})
    response = batches_views.BatchCreateView().post(request)
    assert response.status_code == 400


@pytest.mark.django_db
def test_batch_file_upload_view_passes_sysuserid_to_background_thread():
    fake_file = MagicMock(name='SampleFile')
    fake_file.name = 'upload.csv'
    fake_serializer = MagicMock()
    fake_serializer.is_valid.return_value = True
    fake_serializer.validated_data = {'user_id': 'TestUser', 'file': fake_file, 'title': 'Run'}

    fake_batch_serializer = MagicMock()
    fake_batch_serializer.is_valid.return_value = True

    with patch.object(
        batches_views.BatchFileUploadView, 'serializer_class', _fake_serializer_class(fake_serializer)
    ), patch.object(
        batches_views, 'parse_batch_upload_file', return_value=[{'a': 1}]
    ), patch.object(
        batches_views, 'BatchCreateSerializer', return_value=fake_batch_serializer
    ), patch.object(
        batches_views, 'get_sysuserid_from_logonname', return_value='ID123'
    ) as get_sysuserid, patch.object(
        batches_views.threading, 'Thread'
    ) as thread_cls:
        thread_instance = MagicMock()
        thread_cls.return_value = thread_instance

        response = batches_views.BatchFileUploadView().post(_FakeRequest({}))

    get_sysuserid.assert_called_once_with('TestUser')
    data_set_run_id = DataSetRun.objects.get().id
    thread_cls.assert_called_once_with(
        target=batches_views._execute_batch_upload_in_background,
        args=(data_set_run_id, [{'a': 1}], 'ID123'),
        daemon=True,
    )
    thread_instance.start.assert_called_once()
    assert response.status_code == 201


@pytest.mark.django_db
def test_execute_batch_upload_in_background_passes_createdby_through():
    data_set_run = DataSetRun.objects.create(title='Run', status='InProgress', details='')

    with patch.object(
        batches_views, 'BatchCreateSerializer'
    ) as serializer_cls, patch.object(
        batches_views, 'execute_batch_creation', return_value={'batch_id': 'B-1', 'samples': []}
    ) as execute:
        serializer_cls.return_value.is_valid.return_value = True
        batches_views._execute_batch_upload_in_background(data_set_run.id, [{'a': 1}], 'ID123')

    assert execute.call_args.kwargs['createdby'] == 'ID123'
