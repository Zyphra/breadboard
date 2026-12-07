import json
import os
from pathlib import Path
import subprocess
import sys
import pytest


@pytest.fixture
def cli(tmp_path):
    def invoke(*args):
        env = dict(HOME=str(tmp_path.with_suffix('.home')), PATH=os.defpath, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        return subprocess.run([sys.executable, '-B', '-m', 'breadboard.product.cli.main', '--json', *args],
                              cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    return invoke


def test_pristine_list(cli, tmp_path):
    result = cli('session', 'list')
    assert result.returncode == 0 and json.loads(result.stdout)['data'] == {'count': 0, 'sessions': []}
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(os.name != 'posix' or os.geteuid() == 0, reason='requires unprivileged POSIX permissions')
def test_inaccessible_list(cli, tmp_path):
    (tmp_path / '.breadboard').mkdir(mode=0)
    assert cli('session', 'list').returncode != 0


@pytest.mark.parametrize('unsafe', [False, True], ids=['json-progress', 'ancestor-mode'])
def test_local_run(cli, tmp_path, unsafe):
    profile = 'example/daily_driver.v1.yaml'
    assert cli('harness', 'create', '--out', 'example').returncode == 0
    assert cli('harness', 'lock', profile).returncode == 0
    home = tmp_path.with_suffix('.home')
    home.mkdir(exist_ok=True)
    home.chmod(0o770 if unsafe else 0o700)
    result = cli('harness', 'run', profile, '--local', '--task', 'List files')
    payload = json.loads(result.stdout)
    if unsafe:
        assert result.returncode == 4 and payload['error']['error_code'] == 'ancestor-mode'
        assert str(home) in payload['error']['message'] and 'private HOME' in payload['error']['hint']
    else:
        assert result.returncode == 0 and payload['data']['event_count'] > 0 and 'WORKSPACE' in result.stderr
