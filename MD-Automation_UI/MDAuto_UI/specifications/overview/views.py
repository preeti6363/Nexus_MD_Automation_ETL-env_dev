"""Views owned by the Specifications overview section."""

from http import HTTPStatus
import logging

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .nexus_gateway import (
    NexusSpecificationEditError,
    NexusSpecificationEditGateway,
    NexusSpecificationVersionError,
    NexusSpecificationVersionGateway,
    SPECIFICATION_EDIT_ERROR_DETAIL,
    VERSION_CREATION_ERROR_DETAIL,
)
from .nexus_logging import safe_edit_logging
from .nexus_repository import (
    NexusSpecificationsRepositoryError,
    create_nexus_specifications_repository,
)
from .serializers import (
    SpecificationDetailsRequestSerializer,
    SpecificationEditRequestSerializer,
    SpecificationSearchSerializer,
    SpecificationVersionRequestSerializer,
    SpecificationVersionSourceSerializer,
    SecurityDepartmentSearchSerializer,
)
from .services import (
    NonexistentNexusSpecificationDateError,
    SecurityDepartmentSearchService,
    SpecificationDetailsService,
    SpecificationEditService,
    SpecificationEditOptionsService,
    SpecificationSearchService,
    SpecificationNotProvisionalError,
    SpecificationVersionService,
)


logger = logging.getLogger(__name__)


def get_specification_search_service() -> SpecificationSearchService:
    return SpecificationSearchService(create_nexus_specifications_repository())


def get_specification_edit_options_service() -> SpecificationEditOptionsService:
    return SpecificationEditOptionsService(create_nexus_specifications_repository())


def get_specification_details_service() -> SpecificationDetailsService:
    return SpecificationDetailsService(create_nexus_specifications_repository())


def get_security_department_search_service() -> SecurityDepartmentSearchService:
    return SecurityDepartmentSearchService(create_nexus_specifications_repository())


def get_specification_version_service() -> SpecificationVersionService:
    return SpecificationVersionService(
        create_nexus_specifications_repository(),
        NexusSpecificationVersionGateway(),
    )


def get_specification_edit_service() -> SpecificationEditService:
    return SpecificationEditService(
        create_nexus_specifications_repository(),
        NexusSpecificationEditGateway(),
    )


class SpecificationVersionView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, spec_id, spec_version, *args, **kwargs):
        identity = SpecificationVersionSourceSerializer(
            data={'spec_id': spec_id, 'spec_version': spec_version}
        )
        identity.is_valid(raise_exception=True)
        serializer = SpecificationVersionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            specification = (
                get_specification_version_service().create_specification_version(
                    **identity.validated_data,
                    **serializer.validated_data,
                )
            )
        except (
            NexusSpecificationsRepositoryError,
            NexusSpecificationVersionError,
        ) as error:
            logger.error(
                'Specification version creation failed: error_type=%s',
                type(error).__name__,
            )
            return Response(
                {'detail': VERSION_CREATION_ERROR_DETAIL},
                status=HTTPStatus.BAD_GATEWAY,
            )

        if specification is None:
            return Response(
                {'detail': 'Specification not found.'},
                status=HTTPStatus.NOT_FOUND,
            )
        return Response(specification, status=HTTPStatus.CREATED)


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


class SecurityDepartmentSearchView(APIView):
    def get(self, request, *args, **kwargs):
        serializer = SecurityDepartmentSearchSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        try:
            departments = (
                get_security_department_search_service().search_security_departments(
                    **serializer.validated_data
                )
            )
        except NexusSpecificationsRepositoryError as error:
            logger.error(
                'Security department search failed: error_type=%s',
                type(error).__name__,
            )
            return Response(
                {'detail': 'Unable to retrieve security departments from Nexus.'},
                status=HTTPStatus.BAD_GATEWAY,
            )

        return Response(departments, status=HTTPStatus.OK)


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
    def get_permissions(self):
        if self.request.method == 'PATCH':
            return [AllowAny()]
        return super().get_permissions()

    @safe_edit_logging()
    def patch(self, request, spec_id, spec_version, *args, **kwargs):
        identity = SpecificationVersionSourceSerializer(
            data={'spec_id': spec_id, 'spec_version': spec_version}
        )
        identity.is_valid(raise_exception=True)
        serializer = SpecificationEditRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        edits = dict(serializer.validated_data)
        audit_reason = edits.pop('audit_reason', '')
        try:
            receipt = get_specification_edit_service().edit_specification(
                **identity.validated_data,
                edits=edits,
                audit_reason=audit_reason,
            )
        except SpecificationNotProvisionalError:
            return Response(
                {'detail': 'Only Provisional specifications can be edited.'},
                status=HTTPStatus.CONFLICT,
            )
        except (
            NexusSpecificationsRepositoryError,
            NexusSpecificationEditError,
        ) as error:
            logger.error(
                'Specification edit failed: error_type=%s',
                type(error).__name__,
            )
            return Response(
                {'detail': SPECIFICATION_EDIT_ERROR_DETAIL},
                status=HTTPStatus.BAD_GATEWAY,
            )
        if receipt is None:
            return Response(
                {'detail': 'Specification not found.'},
                status=HTTPStatus.NOT_FOUND,
            )
        return Response(receipt, status=HTTPStatus.OK)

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
