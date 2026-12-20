import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile

snippet = Path("README.md").read_text().split("**curl**")[1].split("```sh")[1].split("```")[0]
with tempfile.TemporaryDirectory() as folder:
    photo = Path(folder) / "me.jpg"
    sample = b"x" * 1048576
    for data, key, valid in [
        (None, "dummy", False),
        (b"", "dummy", False),
        (sample, "", False),
        (sample, "  ", False),
        (sample + b"x", "dummy", False),
        (sample, "dummy", True),
    ]:
        if data is not None:
            photo.write_bytes(data)
        result = subprocess.run(
            ["sh", "-c", 'curl() { cat; }\n' + snippet],
            cwd=folder,
            env={"HUEMN_API_KEY": key, "PATH": os.environ["PATH"]},
            capture_output=True,
            check=False,
        )
        if valid:
            assert result.returncode == 0
            assert json.loads(result.stdout) == {"image": {"base64": base64.b64encode(sample).decode()}}
        else:
            assert result.returncode != 0 and not result.stdout
