from unittest.mock import patch

import pandas as pd

from nexus.connectors import nexus_db


def test_get_sysuserid_from_logonname_returns_first_match():
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({'SYSUSERID': ['ID123']}),
    ) as sql_query_utility:
        result = nexus_db.get_sysuserid_from_logonname('TestUser')

    assert result == 'ID123'
    sql_query_utility.assert_called_once_with(
        "SELECT s.SYSUSERID FROM SYSUSER s WHERE s.LOGONNAME = :logon_name",
        params={'logon_name': 'TestUser'},
    )


def test_get_sysuserid_from_logonname_returns_empty_when_not_found():
    with patch.object(nexus_db.help, 'sql_query_utility', return_value=pd.DataFrame()):
        result = nexus_db.get_sysuserid_from_logonname('unknown.user')

    assert result == ''
