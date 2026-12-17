import json
import os
from pathlib import Path
import shlex
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = 'docker-compose.override.example.yml'


def assistant(*overrides, **settings):
    command = shlex.split(os.environ.get('COMPOSE') or 'docker compose')
    command += ['--env-file', os.devnull, '-f', 'docker-compose.yml']
    for name in overrides:
        command += ['-f', name]
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('COMPOSE_', 'HERMES_', 'PASTEGUARD_', 'JARVIS_'))}
    result = subprocess.run(
        [*command, 'config', '--format', 'json'], cwd=ROOT,
        env={**env, **settings}, text=True, capture_output=True,
    )
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)['services']['assistant']


def mounts(service):
    return {item['target']: item for item in service['volumes']}


class WorkspaceTests(unittest.TestCase):
    def test_workspace_defaults(self):
        service = assistant()
        self.assertEqual(service['working_dir'], '/workspaces')
        env = service['environment']
        self.assertNotIn('HERMES_DEVBOX_WORKSPACE', env)
        self.assertEqual(env['HERMES_TERMINAL_CWD'], '/workspaces')
        custom = assistant(HERMES_TERMINAL_CWD='/workspaces/jarvis')
        self.assertEqual(custom['environment']['HERMES_TERMINAL_CWD'],
                         '/workspaces/jarvis')
        by_target = mounts(service)
        self.assertEqual({t for t in by_target if t.startswith('/workspaces/')},
                         {'/workspaces/jarvis'})
        self.assertNotIn('/workspaces', by_target)
        self.assertEqual(Path(by_target['/workspaces/jarvis']['source']), ROOT)
        for name in ('hermes', 'claude', 'codex'):
            volume = by_target[f'/home/hermes/.{name}']
            self.assertEqual(volume['type'], 'volume')
            self.assertEqual(volume['source'], f'{name}-data')

    def test_optional_workspace_mounts(self):
        self.assertTrue((ROOT / EXAMPLE).is_file(), 'missing override example')
        base = mounts(assistant())
        combined = mounts(assistant(EXAMPLE))
        expected = {'repos': True, 'docs': True, 'notes': True, 'shared': False}
        self.assertEqual(set(combined) - set(base),
                         {f'/workspaces/{name}' for name in expected})
        for target, item in base.items():
            self.assertEqual(combined[target], item)
        for name, read_only in expected.items():
            item = combined[f'/workspaces/{name}']
            self.assertEqual(item['type'], 'bind')
            self.assertEqual(Path(item['source']), Path.home() / name)
            self.assertEqual(item.get('read_only', False), read_only)
            self.assertFalse((item.get('bind') or {}).get('create_host_path', False))

    def test_default_identity(self):
        target = '/home/hermes/.hermes/SOUL.md'
        source = ROOT / 'SOUL.md'
        for files in ((), (EXAMPLE,)):
            by_target = mounts(assistant(*files))
            self.assertIn(target, by_target)
            item = by_target[target]
            self.assertEqual(item['type'], 'bind')
            self.assertEqual(Path(item['source']), source)
            self.assertTrue(item.get('read_only', False))
            self.assertFalse((item.get('bind') or {}).get('create_host_path', False))
        self.assertTrue(source.is_file())
        self.assertIn('Encourage curiosity without turning every idea into a project.',
                      source.read_text(encoding='utf-8'))
