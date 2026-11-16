def normal_login_result(submitted_username, resolved_username):
    if resolved_username != 'Invalid' and resolved_username.lower() == submitted_username.lower():
        return {'user': resolved_username, 'skip_sso': False}, 200
    return {'error': 'Invalid user'}, 400