from typing import Any

from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from columnsettings.models import TableColumnSettings
from columnsettings.serializers import (
    TableColumnSettingsSerializer,
    is_supported_table_id,
    normalize_table_id,
    normalize_user_key,
)


def _detail_response(message: str, response_status: int) -> Response:
    return Response({'detail': message}, status=response_status)


class TableColumnSettingsView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request: Any) -> Response:
        try:
            table_id = self._resolve_table_id(request)
            user_key = self._resolve_user_key(request)
        except ValidationError as error:
            return Response(error.detail, status=status.HTTP_400_BAD_REQUEST)

        if not is_supported_table_id(table_id):
            return _detail_response('Unknown tableid.', status.HTTP_404_NOT_FOUND)

        try:
            settings = TableColumnSettings.objects.get(user_key=user_key, table_id=table_id)
        except TableColumnSettings.DoesNotExist:
            return Response({'table_id': table_id, 'columns': []}, status=status.HTTP_200_OK)

        return Response(TableColumnSettingsSerializer(settings).data, status=status.HTTP_200_OK)

    def put(self, request: Any) -> Response:
        try:
            table_id = self._resolve_table_id(request)
            user_key = self._resolve_user_key(request)
        except ValidationError as error:
            return Response(error.detail, status=status.HTTP_400_BAD_REQUEST)

        if not is_supported_table_id(table_id):
            return _detail_response('Unknown tableid.', status.HTTP_404_NOT_FOUND)

        serializer = TableColumnSettingsSerializer(
            data=request.data,
            context={'tableid': table_id},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        columns = serializer.validated_data['columns']
        with transaction.atomic():
            settings, created = TableColumnSettings.objects.get_or_create(
                user_key=user_key,
                table_id=table_id,
                defaults={'columns_json': columns},
            )

            if not created:
                settings.columns_json = columns
                settings.increment_version()
                settings.save(update_fields=['columns_json', 'version', 'updated_at'])

        return Response(TableColumnSettingsSerializer(settings).data, status=status.HTTP_200_OK)

    @staticmethod
    def _resolve_table_id(request: Any) -> str:
        raw_table_id = request.query_params.get('tableid')
        if raw_table_id is None or not str(raw_table_id).strip():
            raise ValidationError({'detail': 'Query parameter tableid is required.'})

        return normalize_table_id(str(raw_table_id))

    @staticmethod
    def _resolve_user_key(request: Any) -> str:
        raw_user_key = request.headers.get('X-MDAuto-User')
        if raw_user_key is None or not str(raw_user_key).strip():
            raise ValidationError({'detail': 'Header X-MDAuto-User is required.'})

        return normalize_user_key(str(raw_user_key))

