"""Context-local traceback redaction for the specification edit integration."""

from contextlib import contextmanager
from contextvars import ContextVar
import logging


_editing_specification = ContextVar('editing_specification', default=False)


class _EditIntegrationLogFilter(logging.Filter):
    def filter(self, record):
        if _editing_specification.get():
            # Shared clients log safe metadata, but their chained exceptions may
            # contain upstream payloads, credentials or SQL bind parameters.
            record.exc_info = None
            record.exc_text = None
            record.stack_info = None
        return True


for _logger_name in (
    'nexus.connectors.rest_client',
    'specifications.overview.nexus_repository',
):
    logging.getLogger(_logger_name).addFilter(_EditIntegrationLogFilter())


@contextmanager
def safe_edit_logging():
    token = _editing_specification.set(True)
    try:
        yield
    finally:
        _editing_specification.reset(token)
