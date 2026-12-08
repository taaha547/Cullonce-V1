"""M1: process-scoped Facet host and authenticated API client; no ML logic."""
from __future__ import annotations

import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / '.runtime/python/python.exe'


def environment(project: Path, *, offline=False, python_executable=PYTHON):
    env = os.environ.copy()
    for key in ('PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV', 'CONDA_PREFIX'):
        env.pop(key, None)
    paths = {
        'FACET_MODELS_DIR': ROOT / '.runtime/models',
        'HF_HOME': ROOT / '.runtime/huggingface',
        'TORCH_HOME': ROOT / '.runtime/torch',
        'XDG_CACHE_HOME': ROOT / '.runtime/cache',
        'TEMP': project / 'temp', 'TMP': project / 'temp',
    }
    for key, path in paths.items():
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    env.update(FACET_LICENSING_MODE='commercial', FACET_LICENSING_ALLOW_UNCLEAR='0',
               FACET_DEVICE='cpu', FACET_CONFIG=str(project / 'config.json'),
               DB_PATH=str(project / 'facet.db'), PYTHONNOUSERSITE='1',
               HF_HUB_DISABLE_TELEMETRY='1', TOKENIZERS_PARALLELISM='false',
               LC_ALL='C', LC_CTYPE='C', LANG='C',
               HF_HUB_OFFLINE='1' if offline else '0',
               TRANSFORMERS_OFFLINE='1' if offline else '0',
               M1_OFFLINE_GUARD='1' if offline else '0')
    # Child-only search path: never inherit developer Python/Node/Git/toolchains.
    windows = Path(os.environ.get('SystemRoot', r'C:\Windows'))
    env['PATH'] = os.pathsep.join(map(str, (ROOT / '.runtime/exiftool', Path(python_executable).parent, windows / 'System32', windows)))
    return env


class FacetHost:
    def __init__(self, project, photos, *, offline=False, python_executable=PYTHON):
        self.project = Path(project).resolve()
        self.photos = Path(photos).resolve()
        self.project.mkdir(parents=True, exist_ok=True)
        self.python = Path(python_executable).resolve()
        self.env = environment(self.project, offline=offline, python_executable=self.python)
        self.proc = None
        self.token = None
        self.log = None
        self.owned_pids = []
        self.job = None
        self.secret_path = self.project / 'adapter-credential.txt'
        if not self.secret_path.exists():
            self.secret_path.write_text(secrets.token_urlsafe(32), encoding='utf-8')
        self.password = self.secret_path.read_text(encoding='utf-8')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            self.port = sock.getsockname()[1]
        self.url = f'http://127.0.0.1:{self.port}'
        config_path = self.project / 'config.json'
        if not config_path.exists():
            config = {
                'licensing': {'mode': 'commercial', 'allow_unclear': False},
                'models': {'vram_profile': 'legacy', 'profiles': {'legacy': {'saliency_enabled': False}}},
                'viewer': {'password': self.password, 'edition_password': self.password,
                           'scan_directories': [str(self.photos)],
                           'features': {'show_scan_button': True},
                           'mcp': {'enabled': False}, 'cull': {'allow_trash': False}},
            }
            config_path.write_text(json.dumps(config, indent=2), encoding='utf-8')

    def request(self, path, data=None, *, authenticated=True):
        headers = {'Content-Type': 'application/json'}
        if authenticated and self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        body = None if data is None else json.dumps(data).encode()
        request = urllib.request.Request(self.url + path, data=body, headers=headers)
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)

    def start(self, cancelled=None):
        self.log = (self.project / 'server.log').open('ab')
        self.proc = subprocess.Popen(
            [str(self.python), str(ROOT / 'm1/server.py'), '--port', str(self.port)],
            cwd=self.project, env=self.env, stdout=self.log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        self.owned_pids.append(self.proc.pid)
        import win32api
        import win32job
        self.job = win32job.CreateJobObject(None, '')
        limits = win32job.QueryInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation)
        limits['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation, limits)
        process_handle = win32api.OpenProcess(0x0100 | 0x0001, False, self.proc.pid)
        try:
            win32job.AssignProcessToJobObject(self.job, process_handle)
        finally:
            process_handle.Close()
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if cancelled and cancelled():
                raise InterruptedError('Analysis stopped during startup. Choose a folder to continue.')
            if self.proc.poll() is not None:
                raise RuntimeError(f'Facet exited {self.proc.returncode}; see {self.project / "server.log"}')
            try:
                reply = self.request('/api/auth/edition/login', {'password': self.password}, authenticated=False)
                self.token = reply['access_token']
                return self
            except (OSError, ValueError):
                time.sleep(1)
        raise TimeoutError('Facet did not become ready; see server.log')

    def stop(self):
        import psutil
        if self.proc and self.proc.poll() is None:
            parent = psutil.Process(self.proc.pid)
            children = parent.children(recursive=True)
            self.owned_pids.extend(p.pid for p in children)
            for child in children:
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
            parent.terminate()
            _, alive = psutil.wait_procs(children + [parent], timeout=10)
            for process in alive:
                process.kill()
            psutil.wait_procs(alive, timeout=5)
            self.proc.wait(timeout=5)
        if self.log:
            self.log.close()
        if self.job:
            self.job.Close()
            self.job = None

    def run_cli(self, *arguments, timeout=300, script=None):
        """Use an existing Facet CLI job; engine remains owner of its database."""
        import win32api
        import win32job
        if self.job is None:
            self.job = win32job.CreateJobObject(None, '')
            limits = win32job.QueryInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation)
            limits['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation, limits)
        log_path = self.project / 'cli.log'
        with log_path.open('ab') as log:
            process = subprocess.Popen([str(self.python), str(script or ROOT / 'facet/facet.py'), *arguments],
                cwd=self.project, env=self.env, stdout=log, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self.owned_pids.append(process.pid)
            handle = win32api.OpenProcess(0x0100 | 0x0001, False, process.pid)
            try:
                win32job.AssignProcessToJobObject(self.job, handle)
            except BaseException:
                process.kill()
                process.wait()
                raise
            finally:
                handle.Close()
            try:
                result = process.wait(timeout=timeout)
            except BaseException:
                process.kill()
                process.wait()
                raise
        if result:
            raise RuntimeError(f'Facet CLI exited {result}; see {log_path}')
        return {'arguments': list(arguments), 'exit_code': result}

    def __enter__(self):
        try:
            return self.start()
        except BaseException:
            self.stop()
            raise

    def __exit__(self, *exc):
        self.stop()
