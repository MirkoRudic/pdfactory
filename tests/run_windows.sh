#!/usr/bin/env bash
# All tests on Windows (GitHub Actions, testovi.yml). Each test's name goes to the log; the first failure stops.
set -u
run() { echo "== $*"; "$@"; local r=$?; [ $r = 0 ] || { echo "== FAILED ($r): $*"; for f in $(ls -t data/*/logs/*.log data/logs/*.log 2>/dev/null | head -3); do echo "-- $f"; tail -40 "$f"; done; exit $r; }; }
run python -X faulthandler -u tests/test_windows.py
run python -X faulthandler -u tests/test_pdfops.py
run python -X faulthandler -u tests/test_qa.py
run python -X faulthandler -u tests/test_qa_api.py
run python -X faulthandler -u tests/test_qa_1205.py
run python -X faulthandler -u tests/test_update.py
run python -X faulthandler -u tests/test_stability.py
run node tests/test_qa_js.js
run python -m playwright install chromium
run python -X faulthandler -u tests/ui_menus.py
run python -X faulthandler -u tests/ui_stability.py
run python -X faulthandler -u tests/ui_qa_1205.py
run python -X faulthandler -u tests/ui_renamed.py
run python -X faulthandler -u tests/ui_header_widths.py
run python -X faulthandler -u tests/ui_pages_bar.py
echo "== all tests passed"
