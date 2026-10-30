from io import BytesIO
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from unittest.mock import Mock, patch

import pandas as pd
import pytest

from MDAutomation_ETL import Extraction_Verification as extraction_module
from MDAutomation_ETL.fpm import FPM
from MDAutomation_ETL import fpm as fpm_module
from copymaterial import views as copymaterial_views


@pytest.fixture
def extraction_frames():
    return {
        "df_parts": pd.DataFrame(
            [
                {
                    "NAME": "80761466",
                    "REVISION": "001",
                    "TYPE": "Finished Product Part",
                    "SAP_TYPE": "FPP",
                    "SAP_DESCRIPTION": "Product",
                    "DESCRIPTION": "Product description",
                    "STATUS": "Current",
                },
                {
                    "NAME": "80761466-CUP",
                    "REVISION": "001",
                    "TYPE": "Finished Product Part",
                    "SAP_TYPE": "FPP",
                    "SAP_DESCRIPTION": "Cup",
                    "DESCRIPTION": "Cup description",
                    "STATUS": "Current",
                },
            ]
        ),
        "df_specs": pd.DataFrame(
            [
                {
                    "NAME": "80761466",
                    "REVISION": "001",
                    "TYPE": "Finished Product Part",
                    "NO": "1",
                    "CHARACTERISTICS": "Appearance",
                    "CHARACTERISTICS_SPECIFICS": "White",
                    "LOWER_ROUTINE_RELEASE_LIMIT": "",
                    "UPPER_ROUTINE_RELEASE_LIMIT": "",
                    "TARGET": "",
                    "BASIS": "",
                    "APPLICATION": "",
                    "TEST_GROUP": ["Release"],
                    "TEST_METHOD_NAME": ["TM-1"],
                    "TEST_METHOD_SPECIFICS": "",
                    "OTHER_TEST_METHOD_NUMBER": "",
                    "SAMPLING": "",
                    "TEST_METHOD_REFERENCE_DOCUMENT_NAME": ["REF-1"],
                    "METHODS": [],
                    "TEST_METHOD_ORIGIN": "FPM",
                }
            ]
        ),
        "df_methods": pd.DataFrame(
            [
                {
                    "TEST_METHOD_NAME": "TM-1",
                    "TEST_METHOD_REVISION": "002",
                    "TEST_METHOD_DESCRIPTION": "Method",
                    "TEST_METHOD_SAP_DESCRIPTION": "Method SAP",
                }
            ]
        ),
        "df_plants": pd.DataFrame(
            [
                {
                    "NAME": "80761466",
                    "REVISION": "001",
                    "TYPE": "Finished Product Part",
                    "PLANT_NAME": "C104",
                },
                {
                    "NAME": "80761466",
                    "REVISION": "001",
                    "TYPE": "Finished Product Part",
                    "PLANT_NAME": "4106",
                },
            ]
        ),
        "df_componentEquivalents": pd.DataFrame(
            [
                {
                    "PQR_PLANT_CODE": "C104",
                    "STATE": "Release",
                    "PQR_STATE": "Approved",
                    "PART_NAME": "80761466",
                    "PART_REVISION": "001",
                    "PART_TYPE": "Finished Product Part",
                },
                {
                    "PQR_PLANT_CODE": "4106",
                    "STATE": "Release",
                    "PQR_STATE": "Approved",
                    "PART_NAME": "80761466",
                    "PART_REVISION": "001",
                    "PART_TYPE": "Finished Product Part",
                },
            ]
        ),
    }


@pytest.mark.parametrize("site_code", ["C104", "4106"])
def test_construct_initial_query_characterizes_product_and_site_output(
    extraction_frames, site_code
):
    fake_fpm = Mock()
    fake_fpm.query.return_value = extraction_frames
    helper = Mock()
    helper.time_diff.return_value = "0:00:00"
    extractor = extraction_module.Extraction_Verification(helper, None, None)

    with patch.object(extraction_module, "FPM", return_value=fake_fpm):
        parts, methods, equivalents = extractor.construct_initial_query(
            "80761466", site_code, helper
        )

    fake_fpm.query.assert_called_once_with("80761466", "", "")
    fake_fpm.close.assert_called_once_with()
    assert parts[["S_GCAS", "BAP_VERSION", "PLANT", "FP_SITECODE"]].to_dict(
        "records"
    ) == [
        {
            "S_GCAS": "80761466",
            "BAP_VERSION": "001",
            "PLANT": site_code,
            "FP_SITECODE": site_code,
        }
    ]
    assert parts["S_TM_NAME"].tolist() == ["TM-1"]
    assert methods["METHOD_MERGED"].tolist() == ["TM-1.002"]
    assert equivalents["PQR_PLANT_CODE"].tolist() == [site_code]


def test_construct_initial_query_closes_fpm_when_query_fails():
    fake_fpm = Mock()
    fake_fpm.query.side_effect = RuntimeError("extraction failed")
    extractor = extraction_module.Extraction_Verification(Mock(), None, None)

    with patch.object(extraction_module, "FPM", return_value=fake_fpm):
        with pytest.raises(RuntimeError, match="extraction failed"):
            extractor.construct_initial_query("80761466", "C104", Mock())

    fake_fpm.close.assert_called_once_with()


@pytest.mark.parametrize(
    ("request_type", "data", "json_body", "request_name", "expected_kwargs"),
    [
        ("post", '{"key":"value"}', None, "post", {"data": '{"key":"value"}'}),
        ("get", None, None, "get", {}),
        ("delete", None, '{"reason":"cleanup"}', "delete", {"json": '{"reason":"cleanup"}'}),
    ],
)
def test_query_api_characterizes_request_arguments_and_response_summary(
    request_type, data, json_body, request_name, expected_kwargs
):
    fpm = FPM.__new__(FPM)
    fpm.verify = False
    fpm.response_message_summary = []
    fpm.is_okay = True
    fpm.session = Mock()
    response = Mock(ok=True, text="")

    with patch.object(fpm.session, request_name, return_value=response) as request, patch.object(
        fpm, "log"
    ) as log:
        result = fpm.query_api(
            request_type=request_type,
            url="https://fpm.example/api/resource",
            headers={"Authorization": "Bearer test-token"},
            data=data,
            json=json_body,
        )

    assert result is response
    request.assert_called_once_with(
        url="https://fpm.example/api/resource",
        headers={"Authorization": "Bearer test-token"},
        verify=False,
        **expected_kwargs,
    )
    log.assert_called_once_with(
        url="https://fpm.example/api/resource", response=str(response)
    )
    assert fpm.response_message_summary == [
        {
            "response": response,
            "url": "https://fpm.example/api/resource",
            "error_message": "",
        }
    ]
    assert fpm.is_okay is True


def _fpm_for_logging():
    fpm = FPM.__new__(FPM)
    fpm._FPM__username = "test-user"
    fpm._pending_log_records = []
    return fpm


def test_log_buffers_records_until_one_flush():
    fpm = _fpm_for_logging()
    existing_csv = (
        "TIME_STAMP,USERNAME,API_CALL,NAME,REVISION,RESPONSE\n"
        "2026-10-01 12:00:00,existing,/old,,,200\n"
    )
    after_first_csv = existing_csv + "2026-10-01 12:00:01,test-user,/first,,,200\n"
    with patch(
        "MDAutomation_ETL.fpm.get_blob",
        side_effect=[
            BytesIO(existing_csv.encode()),
            BytesIO(after_first_csv.encode()),
        ],
    ) as get_blob, patch(
        "MDAutomation_ETL.fpm.update_blob"
    ) as update_blob:
        fpm.log(url="/first", response="200")
        fpm.log(url="/second", response="201")

        get_blob.assert_not_called()
        update_blob.assert_not_called()
        assert len(fpm._pending_log_records) == 2

        fpm.flush_logs()

    get_blob.assert_called_once_with("fpm.log", container_name="log")
    update_blob.assert_called_once()
    saved_df = update_blob.call_args.args[1]
    assert saved_df["API_CALL"].tolist() == ["/old", "/first", "/second"]
    assert saved_df["RESPONSE"].tolist() == ["200", "200", "201"]
    assert update_blob.call_args.kwargs == {"container": "log"}
    assert fpm._pending_log_records == []


def test_flush_failure_is_visible_and_keeps_pending_records():
    fpm = _fpm_for_logging()
    fpm.log(url="/request", response="200")
    with patch("MDAutomation_ETL.fpm.get_blob", return_value=BytesIO(
        b"TIME_STAMP,USERNAME,API_CALL,NAME,REVISION,RESPONSE\n"
    )), patch("MDAutomation_ETL.fpm.update_blob", side_effect=RuntimeError("blob unavailable")):
        with pytest.raises(RuntimeError, match="blob unavailable"):
            fpm.flush_logs()

    assert len(fpm._pending_log_records) == 1


def test_log_initialization_preserves_existing_blob_reset_behavior():
    fpm = _fpm_for_logging()
    empty_csv = "TIME_STAMP,USERNAME,API_CALL,NAME,REVISION,RESPONSE\n"
    with patch("MDAutomation_ETL.fpm.check_blob_exists", return_value=True), patch(
        "MDAutomation_ETL.fpm.update_blob"
    ) as update_blob, patch(
        "MDAutomation_ETL.fpm.get_blob", return_value=BytesIO(empty_csv.encode())
    ):
        fpm.log(initiate=True)

    assert update_blob.call_count == 2
    assert all(call.args[1].empty for call in update_blob.call_args_list)


def test_close_flushes_logs():
    fpm = _fpm_for_logging()
    with patch.object(fpm, "flush_logs") as flush_logs:
        fpm.close()

    flush_logs.assert_called_once_with()


def test_close_closes_session_even_when_log_flush_fails():
    fpm = _fpm_for_logging()
    fpm.session = Mock()
    fpm.session.close.side_effect = RuntimeError("session close failed")
    with patch.object(
        fpm, "flush_logs", side_effect=RuntimeError("blob unavailable")
    ):
        with pytest.raises(RuntimeError, match="blob unavailable"):
            fpm.close()

    fpm.session.close.assert_called_once_with()


def test_fpm_reuses_one_session_for_login_and_follow_up_requests():
    session = Mock()
    login_response = Mock(ok=True, text="test-token")
    groups_response = Mock()
    groups_response.json.return_value = ["group"]
    user_info_response = Mock()
    user_info_response.json.return_value = {"username": "test-user"}
    session.post.return_value = login_response
    session.get.side_effect = [groups_response, user_info_response]

    with patch.object(fpm_module, "ONLINE", True), patch.object(
        fpm_module.requests, "Session", return_value=session
    ) as session_factory, patch.object(fpm_module.urllib3, "disable_warnings"), patch.object(
        FPM, "log"
    ):
        fpm = FPM("TEST", "test-user", "test-password")
        assert fpm.get_finished_product_groups() == ["group"]
        assert fpm.user_information() == {"username": "test-user"}
        fpm.close()

    session_factory.assert_called_once_with()
    policy = session.cookies.set_policy.call_args.args[0]
    assert policy.allowed_domains() == ()
    assert session.post.call_count == 1
    assert session.get.call_count == 2
    assert session.get.call_args.kwargs["headers"]["Authorization"] == "Bearer test-token"
    session.close.assert_called_once_with()


def test_session_closes_when_login_raises():
    session = Mock()
    session.post.side_effect = RuntimeError("login failed")

    with patch.object(fpm_module, "ONLINE", True), patch.object(
        fpm_module.requests, "Session", return_value=session
    ), patch.object(fpm_module.urllib3, "disable_warnings"), patch.object(FPM, "log"):
        with pytest.raises(RuntimeError, match="login failed"):
            FPM("TEST", "test-user", "test-password")

    session.close.assert_called_once_with()


def test_session_reuses_tcp_connection_without_adding_cookie_state():
    received = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            received.append((self.client_address, self.headers.get("Cookie")))
            body = b'{"ok":true}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Set-Cookie", "new-state=unexpected; Path=/")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with patch.object(FPM, "log"), patch.object(FPM, "login", return_value="token"):
            fpm = FPM("TEST", "test-user", "test-password")
            try:
                for _ in range(2):
                    response = fpm.query_api(
                        "get", f"http://127.0.0.1:{server.server_port}/api/resource",
                    )
                    assert response.json() == {"ok": True}
            finally:
                fpm.close()
        assert len(received) == 2
        assert received[0][0] == received[1][0]
        assert [cookie for _, cookie in received] == [None, None]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_bom_recursion_preserves_order_revisions_and_metadata_requests():
    root_data = {
        "identifier": "ROOT",
        "revision": "001",
        "type": "Finished Product Part",
        "parts": [
            {"name": "SUB", "revision": "003", "type": "Finished Product Part"},
            {"name": "SUB", "revision": "003", "type": "Finished Product Part"},
            {"name": "FORM", "revision": "002", "type": "Formulation Part"},
        ],
    }
    sub_data = {
        "identifier": "SUB",
        "revision": "003",
        "type": "Finished Product Part",
        "parts": [{"name": "RAW", "revision": "005", "type": "Raw Material"}],
    }

    def response(data):
        result = Mock(ok=True, text="200")
        result.json.return_value = data
        return result

    fpm = FPM.__new__(FPM)
    fpm.url = "https://fpm.example/api"
    fpm.headers = {"Authorization": "Bearer test-token"}
    fpm.verify = False
    fpm.session = Mock()
    fpm.session.get.side_effect = [
        response(root_data),
        response(root_data),
        response(sub_data),
        response(sub_data),
    ]
    fpm.response_message_summary = []
    fpm.is_okay = True
    fpm._pending_log_records = []
    fpm._FPM__username = "test-user"
    fpm.save_json_to_file = Mock()
    fpm.get_formulas_bom = Mock(
        return_value=pd.DataFrame(
            [
                {
                    "PARENT_NAME": "FORM",
                    "PARENT_REVISION": "002",
                    "PARENT_TYPE": "Formulation Part",
                    "NAME": "FORM",
                    "REVISION": "002",
                    "TYPE": "Formulation Part",
                    "DESCRIPTION": "",
                    "SAP_DESCRIPTION": "",
                    "DEV_COMMENTS": "",
                    "SOURCE_FILE": "",
                }
            ]
        )
    )

    result = fpm.get_populated_specification_bom(
        "ROOT", "001", "Finished Product Part"
    )

    assert result[["NAME", "REVISION", "TYPE"]].to_dict("records") == [
        {"NAME": "FORM", "REVISION": "002", "TYPE": "Formulation Part"},
        {
            "NAME": "ROOT",
            "REVISION": "001",
            "TYPE": "Finished Product Part",
        },
        {"NAME": "SUB", "REVISION": "003", "TYPE": "Finished Product Part"},
        {"NAME": "FORM", "REVISION": "002", "TYPE": "Formulation Part"},
        {"NAME": "RAW", "REVISION": "005", "TYPE": "Raw Material"},
        {"NAME": "SUB", "REVISION": "003", "TYPE": "Finished Product Part"},
    ]
    fpm.get_formulas_bom.assert_called_once_with(
        "FORM", "002", "Formulation Part"
    )
    assert [
        request.kwargs["url"] for request in fpm.session.get.call_args_list
    ] == [
        "https://fpm.example/api/specifications/ROOT,001,Finished Product Part",
        "https://fpm.example/api/specifications/ROOT,001,Finished Product Part",
        "https://fpm.example/api/specifications/SUB,003,Finished Product Part",
        "https://fpm.example/api/specifications/SUB,003,Finished Product Part",
    ]


def test_query_api_preserves_http_failure_decision():
    fpm = FPM.__new__(FPM)
    fpm.verify = False
    fpm.response_message_summary = []
    fpm.is_okay = True
    fpm.session = Mock()
    response = Mock(ok=False, text="request rejected")

    with patch.object(fpm.session, "get", return_value=response), patch.object(fpm, "log"):
        result = fpm.query_api(
            request_type="get",
            url="https://fpm.example/api/resource",
            headers={},
        )

    assert result is response
    assert fpm.is_okay is False
    assert fpm.response_message_summary[0]["error_message"] == "request rejected"


def test_copy_material_closes_fpm_after_preserved_explicit_login():
    item = Mock()

    class FakeQuerySet:
        def filter(self, **kwargs):
            return self

        def exists(self):
            return True

        def __iter__(self):
            return iter([item])

    queryset = FakeQuerySet()
    fpm = Mock()
    fpm.login.return_value = "test-token"
    config_fpm = Mock()
    config_fpm.env.return_value = "TEST"
    config_fpm.un.return_value = "test-user"
    config_fpm.pw.return_value = "test-password"
    labvantage = Mock()
    labvantage.rest_policy_connectivity_rest_test.return_value.ok = True
    request = Mock()
    request.query_params.get.side_effect = lambda key: (
        "item-1" if key == "id" else None
    )

    with patch.object(copymaterial_views.CopyMaterialItem, "objects") as manager, patch.object(
        copymaterial_views, "MdmaConfig"
    ) as mdma_config, patch.object(copymaterial_views, "Config_FPM", return_value=config_fpm), patch.object(
        copymaterial_views, "FPM", return_value=fpm
    ), patch.object(copymaterial_views, "Services", return_value=labvantage), patch.object(
        copymaterial_views, "Enovia"
    ) as enovia, patch.object(copymaterial_views.threading, "Thread") as thread:
        manager.none.return_value = queryset
        mdma_config.get_instance.return_value = Mock()
        response = copymaterial_views.TriggerCopymaterial().post(request)

    assert response.status_code == 200
    fpm.login.assert_called_once_with("test-user", "test-password")
    fpm.close.assert_called_once_with()
    enovia.assert_called_once_with(mdma_config.get_instance.return_value, "test-token")
    thread.return_value.start.assert_called_once_with()
