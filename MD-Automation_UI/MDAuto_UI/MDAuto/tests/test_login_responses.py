from MDAuto.login_responses import normal_login_result


def test_invalid_normal_login_returns_bad_request_payload():
    assert normal_login_result('unknown.user', 'Invalid') == (
        {'error': 'Invalid user'}, 400,
    )


def test_mismatched_canonical_username_returns_bad_request_payload():
    assert normal_login_result('submitted.user', 'different.user') == (
        {'error': 'Invalid user'}, 400,
    )


def test_matching_normal_login_returns_sso_payload():
    assert normal_login_result('Ochman.M', 'ochman.m') == (
        {'user': 'ochman.m', 'skip_sso': False}, 200,
    )