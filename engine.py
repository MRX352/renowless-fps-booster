"""Reversible Windows optimizations. No service disabling or memory purging."""
import json
import os
import re
import subprocess
from pathlib import Path
import psutil

HIGH_PERFORMANCE = '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
GUID = re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}')
PROFILES = {'Safe': (False, False, False), 'Gaming': (True, True, False), 'Extreme': (True, True, True)}
BLOCKED = {'explorer.exe','dwm.exe','taskmgr.exe','winlogon.exe','csrss.exe','lsass.exe','services.exe','svchost.exe','system','registry','python.exe','pythonw.exe','renowlessfpsbooster.exe','steam.exe','epicgameslauncher.exe','discord.exe','easyanticheat.exe','beservice.exe'}

def norm(path):
    return os.path.normcase(os.path.abspath(path))

class WindowsBackend:
    def _power(self, *args):
        result = subprocess.run(['powercfg.exe', *args], capture_output=True, text=True, errors='replace', timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode: raise RuntimeError((result.stderr or result.stdout or 'powercfg falhou').strip())
        return result.stdout
    def power(self):
        match = GUID.search(self._power('/getactivescheme'))
        if not match: raise RuntimeError('Plano de energia não identificado')
        return match.group().lower()
    def plans(self): return {s.lower() for s in GUID.findall(self._power('/list'))}
    def set_power(self, guid): self._power('/setactive', guid)
    def game_mode(self):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\GameBar') as k:
                value, typ = winreg.QueryValueEx(k, 'AutoGameModeEnabled')
                if typ != winreg.REG_DWORD: raise RuntimeError('Tipo de registro inesperado')
                return value
        except FileNotFoundError: return None
    def set_game_mode(self, value):
        import winreg
        key = r'Software\Microsoft\GameBar'
        if value is None:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, 'AutoGameModeEnabled')
            except FileNotFoundError: pass
        else:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, 'AutoGameModeEnabled', 0, winreg.REG_DWORD, value)
    def process(self, pid): return psutil.Process(pid)
    def eligible(self, p):
        try:
            exe = p.exe()
            windows = norm(os.environ.get('WINDIR', r'C:\Windows'))
            return (p.pid != os.getpid() and p.pid > 4 and p.username().lower() == psutil.Process().username().lower()
                    and p.name().lower() not in BLOCKED and not norm(exe).startswith(windows + os.sep)
                    and bool(exe) and exe.lower().endswith('.exe'))
        except (psutil.Error, OSError): return False
    def priority(self, p): return int(p.nice())
    def set_priority(self, p, value): p.nice(value)
    def above(self): return int(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
    def high(self): return int(psutil.HIGH_PRIORITY_CLASS)
    def below(self): return int(psutil.BELOW_NORMAL_PRIORITY_CLASS)

class Engine:
    def __init__(self, journal, backend=None):
        self.path = Path(journal)
        self.b = backend or WindowsBackend()
        self.data = self._load()
    def _load(self):
        if not self.path.exists(): return {'entries': [], 'target': None}
        data = json.loads(self.path.read_text(encoding='utf-8'))
        if not isinstance(data.get('entries'), list): raise ValueError('Backup inválido; não sobrescrevido.')
        return data
    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        with tmp.open('w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, self.path)
    @property
    def active(self): return self.data.get('target') is not None or bool(self.data['entries'])
    def _record(self, entry, action):
        self.data['entries'].append(entry)
        try: self._save()
        except Exception:
            self.data['entries'].pop(); raise
        action()  # journal already persisted even if the operation fails
    def _priority(self, p, requested, lower=False):
        if not self.b.eligible(p): raise RuntimeError('Processo protegido ou não elegível')
        old = self.b.priority(p)
        # Windows priority class numeric values are not ordinal.
        rank = {64:0, 16384:1, 32:2, 32768:3, 128:4, 256:5}
        if old not in rank or requested not in rank: raise RuntimeError('Prioridade desconhecida')
        if (lower and rank[old] <= rank[requested]) or (not lower and rank[old] >= rank[requested]): return False
        self._record({'kind':'priority','pid':p.pid,'created':p.create_time(),'old':old,'new':requested}, lambda: self.b.set_priority(p, requested))
        return True
    def start(self, pid, profile, background=(), enable_game_mode=True):
        if self.active: raise RuntimeError('Restaure a sessão anterior primeiro')
        power, game_mode, extreme = PROFILES[profile]
        p = self.b.process(pid)
        if not self.b.eligible(p): raise RuntimeError('Selecione um executável de jogo elegível')
        self.data['target'] = {'pid':pid,'created':p.create_time(),'name':p.name()}
        try: self._save()
        except Exception:
            self.data['target'] = None; raise
        logs = []
        def attempt(label, f):
            try: logs.append(f'{label}: {f() or "já adequado"}')
            except Exception as e: logs.append(f'{label}: não aplicado ({e})')
        attempt('Prioridade do jogo', lambda: 'ajustada' if self._priority(p, self.b.high() if extreme else self.b.above()) else 'já adequada')
        if power:
            def energy():
                old = self.b.power()
                if old == HIGH_PERFORMANCE: return 'já ativo'
                if HIGH_PERFORMANCE not in self.b.plans(): return 'plano Alto desempenho indisponível; mantido atual'
                self._record({'kind':'power','old':old,'new':HIGH_PERFORMANCE}, lambda: self.b.set_power(HIGH_PERFORMANCE))
                return 'Alto desempenho ativado'
            attempt('Energia', energy)
        if game_mode and enable_game_mode:
            def gm():
                old = self.b.game_mode()
                if old == 1: return 'já ligado'
                self._record({'kind':'game_mode','old':old,'new':1}, lambda: self.b.set_game_mode(1))
                return 'preferência ativada (pode exigir reiniciar o jogo)'
            attempt('Modo de Jogo', gm)
        if extreme:
            for bg_pid in set(background) - {pid}:
                attempt(f'Processo secundário {bg_pid}', lambda bp=bg_pid: 'prioridade reduzida' if self._priority(self.b.process(bp), self.b.below(), lower=True) else 'já adequada')
        return logs
    def target_alive(self):
        t = self.data.get('target')
        if not t: return False
        try:
            p = self.b.process(t['pid'])
            return p.create_time() == t['created'] and p.is_running()
        except psutil.NoSuchProcess: return False
        except psutil.AccessDenied: return True
    def restore(self):
        logs = []; remaining = []
        for e in reversed(self.data['entries']):
            kind = e['kind']
            try:
                if kind == 'priority':
                    try: p = self.b.process(e['pid']); same = p.create_time() == e['created']
                    except psutil.NoSuchProcess: same = False
                    if same and self.b.priority(p) == e['new']: self.b.set_priority(p, e['old'])
                elif kind == 'power':
                    if self.b.power() == e['new']: self.b.set_power(e['old'])
                elif kind == 'game_mode':
                    if self.b.game_mode() == e['new']: self.b.set_game_mode(e['old'])
                else: raise RuntimeError('Tipo de backup desconhecido')
                logs.append(f'Restauração: {kind} verificado')
            except Exception as exc:
                remaining.append(e); logs.append(f'Falha ao restaurar {kind}: {exc}')
        self.data['entries'] = list(reversed(remaining)); self.data['target'] = None
        self._save()
        return logs or ['Nenhuma alteração pendente.']
