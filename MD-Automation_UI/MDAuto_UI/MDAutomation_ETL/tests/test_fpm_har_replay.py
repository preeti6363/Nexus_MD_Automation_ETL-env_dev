"""Opt-in local replay: set FPM_REPLAY_HAR and FPM_REPLAY_SNAPSHOTS."""

import ast
import datetime
from io import BytesIO
import itertools
import json
import os
from pathlib import Path
import re
from string import ascii_uppercase
import subprocess
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest
import requests


BACKEND = Path(__file__).resolve().parents[2]
ROOT = BACKEND.parents[1]
BASELINE = "528b055e64954280a24f0d1b2e23cc366dbb1bcf"


def _classes(source, filename, namespace):
    tree = ast.parse(source, filename=filename)
    tree.body = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    exec(compile(tree, filename, "exec"), namespace)


def fpm_sources():
    relative = "MD-Automation_UI/MDAuto_UI/MDAutomation_ETL/fpm.py"
    baseline = subprocess.run(
        ["git", "--no-pager", "show", f"{BASELINE}:{relative}"],
        cwd=ROOT, check=True, capture_output=True, encoding="utf-8",
    ).stdout
    current = (BACKEND / "MDAutomation_ETL" / "fpm.py").read_text(encoding="utf-8-sig")
    return baseline, current


def variant_class(phase, baseline_source, current_source, namespace):
    from http.cookiejar import DefaultCookiePolicy

    namespace["DefaultCookiePolicy"] = DefaultCookiePolicy
    current_namespace = dict(namespace)
    _classes(current_source, "current-fpm.py", current_namespace)
    current = current_namespace["FPM"]
    if phase == "combined":
        return current, current_namespace
    baseline_namespace = dict(namespace)
    _classes(baseline_source, "baseline-fpm.py", baseline_namespace)
    baseline = baseline_namespace["FPM"]
    if phase == "baseline":
        baseline.close = lambda self: None
        return baseline, baseline_namespace

    class BufferedFPM(baseline):
        log = current.log
        flush_logs = current.flush_logs
        close = current.close

        def __init__(self, *args, **kwargs):
            self._pending_log_records = []
            try:
                super().__init__(*args, **kwargs)
            except Exception:
                self.close()
                raise

    return BufferedFPM, current_namespace


def snapshot_run(payload, snapshot_directory, phase, sources):
    request_keys = []
    uploads = []
    blob = b"TIME_STAMP,USERNAME,API_CALL,NAME,REVISION,RESPONSE\n"
    sessions = []

    def request(method, url, **kwargs):
        route = url.split("/api/", 1)[1]
        response = requests.Response()
        response.status_code = 200
        if route == "users/login":
            response._content = b'"offline-token"'
            request_keys.append((method, route))
            return response
        endpoint, identity = route.split("/", 1)
        name, revision, part_type = identity.split(",", 2)
        suffix = "formulas" if endpoint == "formulas" else "specficiations"
        path = snapshot_directory / f"{name}.{revision} {suffix}.json"
        response._content = path.read_bytes()
        request_keys.append((method, route))
        return response

    def session():
        transport = Mock()
        for method in ("get", "post", "delete"):
            getattr(transport, method).side_effect = (
                lambda _method=method, **kwargs: request(_method, **kwargs)
            )
        sessions.append(transport)
        return transport

    transport = SimpleNamespace(Session=session)
    for method in ("get", "post", "delete"):
        setattr(
            transport, method,
            lambda _method=method, **kwargs: request(_method, **kwargs),
        )

    def update_blob(name, frame, container="test"):
        nonlocal blob
        blob = frame.to_csv(index=False).encode()
        uploads.append(len(frame))

    ns = {
        "pd": pd, "np": np, "json": json, "os": os,
        "tempfile": tempfile, "datetime": datetime, "time": time,
        "requests": transport, "urllib3": SimpleNamespace(disable_warnings=lambda: None),
        "ONLINE": True, "__file__": str(BACKEND / "MDAutomation_ETL" / "fpm.py"),
        "get_blob": lambda *args, **kwargs: BytesIO(blob),
        "update_blob": update_blob,
        "check_blob_exists": lambda **kwargs: True,
    }
    _classes(
        (BACKEND / "MDAutomation_ETL" / "jparser.py").read_text(),
        "jparser.py", ns,
    )
    cls, _ = variant_class(phase, *sources, ns)
    client = cls("TEST", "offline-user", "offline-password")
    client.save_json_to_file = lambda *args: None
    try:
        frames = client.query(payload["GCAS"], "", "")
    finally:
        client.close()
    ns.update({
        "FPM": lambda *args: SimpleNamespace(
            query=lambda *args: {key: value.copy(deep=True) for key, value in frames.items()},
            close=lambda: None,
        ),
        "cf": SimpleNamespace(env=lambda: "", un=lambda: "", pw=lambda: ""),
        "re": re, "itertools": itertools, "ascii_uppercase": ascii_uppercase,
        "today": datetime.date.today(),
    })
    _classes(
        (BACKEND / "MDAutomation_ETL" / "helper_functions.py").read_text(encoding="utf-8-sig"),
        "helper_functions.py", ns,
    )
    helper = ns["helper_functions"].__new__(ns["helper_functions"])
    _classes(
        (BACKEND / "MDAutomation_ETL" / "Extraction_Verification.py").read_text(),
        "Extraction_Verification.py", ns,
    )
    extraction = ns["Extraction_Verification"](helper, None, None)
    extraction.units_pull = lambda key: {}
    result = {}
    try:
        arr, methods, components = extraction.construct_initial_query(
            payload["GCAS"], payload["SiteCode"], helper,
        )
        arr = extraction.enovia_row_splitting(arr)
        arr, _ = extraction.data_pull(
            [payload["GCAS"]], [payload["SiteCode"]], helper, None, None, arr, methods,
        )
        _classes(
            (BACKEND / "MDAutomation_ETL" / "Prod_Load_Staging.py").read_text(),
            "Prod_Load_Staging.py", ns,
        )
        products = ns["Prod_Load_Staging"](helper, None, None).prod_stage(
            payload, arr, "", helper, None, None,
        )
        result.update(arr=arr, components=components, products=products)
    except (ValueError, KeyError) as error:
        result["error"] = (type(error).__name__, str(error))
    return {
        "frames": frames, "result": result, "requests": request_keys,
        "uploads": uploads, "log": pd.read_csv(BytesIO(blob)).fillna(""),
        "sessions": sessions,
    }


@pytest.mark.parametrize("site", ["C104", "4106"])
def test_real_har_snapshots_preserve_frames_requests_and_outcome(site):
    har_path = os.getenv("FPM_REPLAY_HAR")
    snapshot_path = os.getenv("FPM_REPLAY_SNAPSHOTS")
    if not har_path or not snapshot_path:
        pytest.skip("Local HAR and response snapshots were not configured")
    har = json.loads(Path(har_path).read_text(encoding="utf-8-sig"))
    payload = next(
        json.loads(entry["request"]["postData"]["text"])
        for entry in har["log"]["entries"]
        if "productapi/" in entry["request"]["url"]
        and json.loads(entry["request"]["postData"]["text"])["SiteCode"] == site
    )
    sources = fpm_sources()
    baseline = snapshot_run(payload, Path(snapshot_path), "baseline", sources)
    for phase in ("logging", "combined"):
        actual = snapshot_run(payload, Path(snapshot_path), phase, sources)
        assert actual["requests"] == baseline["requests"]
        assert len(actual["requests"]) == 163
        for key in baseline["frames"]:
            pd.testing.assert_frame_equal(actual["frames"][key], baseline["frames"][key])
        assert actual["result"].keys() == baseline["result"].keys()
        for key, expected in baseline["result"].items():
            if isinstance(expected, pd.DataFrame):
                pd.testing.assert_frame_equal(actual["result"][key], expected)
            else:
                assert actual["result"][key] == expected
        columns = ["USERNAME", "API_CALL", "NAME", "REVISION", "RESPONSE"]
        pd.testing.assert_frame_equal(
            actual["log"][columns], baseline["log"][columns],
        )
        assert len(baseline["uploads"]) == 165
        assert len(actual["uploads"]) == 3
        if phase == "combined":
            assert len(actual["sessions"]) == 1
            actual["sessions"][0].close.assert_called_once_with()
        else:
            assert not actual["sessions"]
    if site == "C104":
        assert baseline["result"]["error"] == (
            "ValueError", "cannot set a frame with no defined index and a scalar",
        )
    else:
        assert len(baseline["result"]["arr"]) == 327
        assert len(baseline["result"]["products"]) == 30
