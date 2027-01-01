#!/usr/bin/env bash
# Installs the Apple TV library (pyatv) and what it needs. Nothing here has to be compiled:
# pyatv's one compiled part (miniaudio, for playing audio files) is not used by this plugin,
# so it is left out and a small stand-in in stubs/ is used instead.
cd "$(dirname "$0")"
echo "Apple TV: installing the library, this can take a minute"
if [ -x ".venv/bin/pip3" ]; then
    PIP=".venv/bin/pip3"; OPT=""
else
    PIP="pip3"; OPT="--user"
fi
$PIP install --prefer-binary $OPT -r requirements.txt && $PIP install --prefer-binary --no-deps $OPT pyatv==0.18.0
status=$?
if [ $status -ne 0 ]; then
    echo "Apple TV: INSTALL FAILED (pip exit code $status). See the lines above for the reason."
fi
exit $status
