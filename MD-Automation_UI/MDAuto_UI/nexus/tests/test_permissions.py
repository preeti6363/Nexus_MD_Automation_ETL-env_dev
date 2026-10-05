from nexus.permissions import format_site_access_denial


def test_format_site_access_denial_formats_a_single_site():
    assert format_site_access_denial(['SITE_A']) == (
        'User does not have access to site(s): SITE_A'
    )


def test_format_site_access_denial_sorts_multiple_sites():
    assert format_site_access_denial(['SITE_B', 'SITE_A']) == (
        'User does not have access to site(s): SITE_A, SITE_B'
    )


def test_format_site_access_denial_handles_no_site_values():
    assert format_site_access_denial([]) == (
        'User does not have access to site(s): none'
    )
