import os
import subprocess

os.chdir('/Users/rachamallasravankumar/LTX/trading-bot/backend')
venv_python = '/Users/rachamallasravankumar/LTX/trading-bot/backend/.venv/bin/python'

with open('uvicorn_crash.log', 'w') as f:
    process = subprocess.Popen(
        [venv_python, '-c', 'import main'],
        stdout=f,
        stderr=subprocess.STDOUT
    )
    process.wait()

print("Log written to uvicorn_crash.log")
