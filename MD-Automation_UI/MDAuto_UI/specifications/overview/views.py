"""Views owned by the Specifications overview section."""

from http import HTTPStatus
import logging

from rest_framework.response import Response
from rest_framework.views import APIView

from .nexus_repository import (
    NexusSpecificationsRepositoryError,
    create_nexus_specifications_repository,
)
from .serializers import (
    SpecificationDetailsRequestSerializer,
    SpecificationSearchSerializer,
)
from .services import (
    NonexistentNexusSpecificationDateError,
    SpecificationDetailsService,
    SpecificationEditOptionsService,
    SpecificationSearchService,
)


logger = logging.getLogger(__name__)


def get_specification_search_service() -> SpecificationSearchService:
    return SpecificationSearchService(create_nexus_specifications_repository())


def get_specification_edit_options_service() -> SpecificationEditOptionsService:
    return SpecificationEditOptionsService(create_nexus_specifications_repository())


def get_specification_details_service() -> SpecificationDetailsService:
    return SpecificationDetailsService(create_nexus_specifications_repository())


class SpecificationView(APIView):
    def get(self, request, *args, **kwargs):
        serializer = SpecificationSearchSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        try:
            specifications = get_specification_search_service().search_specifications(
                **serializer.validated_data
            )
        except NexusSpecificationsRepositoryError as error:
            logger.error(
                'Specification database search failed: error_type=%s',
                type(error).__name__,
            )
            return Response(
                {'detail': 'Unable to search specifications in Nexus.'},
                status=HTTPStatus.BAD_GATEWAY,
            )

        return Response(specifications, status=HTTPStatus.OK)


class SpecificationEditOptionsView(APIView):
    def get(self, request, *args, **kwargs):
        try:
            edit_options = get_specification_edit_options_service().get_edit_options()
        except NexusSpecificationsRepositoryError as error:
            logger.exception(
                'Specification edit options query failed: error_type=%s',
                type(error).__name__,
            )
            return Response(
                {
                    'detail': (
                        'Unable to retrieve specification edit options from Nexus.'
                    )
                },
                status=HTTPStatus.BAD_GATEWAY,
            )

        return Response(edit_options, status=HTTPStatus.OK)


class SpecificationDetailsView(APIView):
    def get(self, request, spec_id, spec_version, *args, **kwargs):
        serializer = SpecificationDetailsRequestSerializer(
            data={
                'spec_id': spec_id,
                'spec_version': spec_version,
            }
        )
        serializer.is_valid(raise_exception=True)

        try:
            specification = (
                get_specification_details_service().get_specification_details(
                    **serializer.validated_data
                )
            )
        except (
            NexusSpecificationsRepositoryError,
            NonexistentNexusSpecificationDateError,
        ) as error:
            logger.exception(
                'Specification details query failed: error_type=%s',
                type(error).__name__,
            )
            return Response(
                {'detail': 'Unable to retrieve specification details from Nexus.'},
                status=HTTPStatus.BAD_GATEWAY,
            )

        if specification is None:
            return Response(
                {'detail': 'Specification not found.'},
                status=HTTPStatus.NOT_FOUND,
            )
        return Response(specification, status=HTTPStatus.OK)
