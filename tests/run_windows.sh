#!/usr/bin/env bash
# All tests on Windows (GitHub Actions, testovi.yml). Each test's name goes to the log; the first failure stops.
set -u
run() { echo "== $*"; "$@"; local r=$?; [ $r = 0 ] || { echo "== FAILED ($r): $*"; exit $r; }; }
run python -X faulthandler -u tests/test_windows.py
run python -X faulthandler -u tests/test_pdfops.py
run python -X faulthandler -u tests/test_qa.py
run python -X faulthandler -u tests/test_qa_api.py
run node tests/test_qa_js.js
run python -m pip install -q playwright
run python -m playwright install chromium
run python -X faulthandler -u tests/ui_menus.py
echo "== all tests passed"
