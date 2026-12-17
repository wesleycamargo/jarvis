import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class StartupTests(unittest.TestCase):
    def test_workspace_on_restart(self):
        dockerfile = (ROOT / 'Dockerfile').read_text(encoding='utf-8')
        command = shlex.split(dockerfile.split('CMD ', 1)[1].replace('\\\n', ''))[-1]
        # Stand in for the two external commands; never start a real gateway.
        stub = """
        hermes() {
            case "$*" in
                'config get terminal.cwd') echo "$saved" ;;
                'config get terminal.backend') echo "$backend" ;;
                'config set terminal.cwd /workspaces') saved=$4 ;;
                *) exit 2 ;;
            esac
        }
        hermes-start-services() { echo "$saved"; exit 0; }
        """
        with tempfile.TemporaryDirectory() as home:
            (Path(home) / '.wes-webapp-password-configured').touch()
            for saved, backend, requested, expected in [
                ('/workspaces/jarvis', 'local', '/workspaces', '/workspaces'),
                ('/workspaces/repos', 'local', '/workspaces', '/workspaces/repos'),
                ('/workspaces/jarvis', 'ssh', '/workspaces', '/workspaces/jarvis'),
                ('/workspaces/jarvis', 'local', '/workspaces/jarvis', '/workspaces/jarvis'),
                ('/workspaces', 'local', '/workspaces', '/workspaces'),
            ]:
                with self.subTest(saved=saved, backend=backend, requested=requested):
                    result = subprocess.run(
                        ['bash', '-c', stub + command], check=True, timeout=5,
                        env={'HOME': home, 'PATH': os.defpath, 'saved': saved,
                             'backend': backend, 'HERMES_TERMINAL_CWD': requested},
                        text=True, capture_output=True,
                    )
                    self.assertEqual(result.stdout.strip(), expected)
