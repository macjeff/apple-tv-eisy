#!/usr/bin/env bash
# Builds the Apple TV library (pyatv). Part of it is compiled, so this takes a few minutes.
cd "$(dirname "$0")"
echo "Apple TV: installing the library, this can take a few minutes"
if [ -x ".venv/bin/pip3" ]; then
    .venv/bin/pip3 install --prefer-binary -r requirements.txt
else
    pip3 install --prefer-binary -r requirements.txt --user
fi
status=$?
if [ $status -ne 0 ]; then
    echo "Apple TV: INSTALL FAILED (pip exit code $status). See the lines above for the reason."
fi
exit $status
