"""Enable the official QQ plugin on a stopped, owner-only pilot instance."""
from pathlib import Path
import subprocess
import sys
import tomlkit

from prepare import save

instance = Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, str(Path(__file__).with_name("check_scope.py")), str(instance)], check=True)
path = instance / "config/builtin_plugins/qq_official_adapter/config.toml"
config = tomlkit.loads(path.read_text("utf-8"))
config["plugin"]["enabled"] = True
save(path, config)
