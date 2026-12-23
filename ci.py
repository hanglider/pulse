"""Run GitLab job commands on an isolated GitHub-hosted runner."""
import subprocess
import sys
from pathlib import Path

import yaml

job = yaml.safe_load(Path(".gitlab-ci.yml").read_text())[sys.argv[1]]
try:
    for command in job["script"]:
        print("+", command, flush=True)
        subprocess.run(["bash", "-eo", "pipefail", "-c", command], check=True)
finally:
    for command in job.get("after_script", []):
        subprocess.run(["bash", "-c", command], check=True)
