from collections.abc import Iterable


def format_site_access_denial(sites: Iterable[object]) -> str:
    site_ids = sorted({str(site).strip() for site in sites if site})
    denied_sites = ', '.join(site_ids) if site_ids else 'none'
    return f"User does not have access to site(s): {denied_sites}"
