import os
import sys
import time
import json
from pathlib import Path
import psutil
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt, QTimer, QProcess, QLockFile
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QLineEdit, QFileDialog, QCheckBox, QListWidget, QListWidgetItem, QPlainTextEdit, QMessageBox, QFrame, QProgressBar, QGridLayout, QGroupBox)
from engine import Engine, norm
from benchmark import analyze_csv

ROOT = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Renowless' / 'FPSBooster'
ROOT.mkdir(parents=True, exist_ok=True)
BASE = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
STYLE = '''QWidget {background:#13111c;color:#eae6f4;font-family:Segoe UI;font-size:13px;} QMainWindow {background:#100e17;} QLabel#brand {font-size:26px;font-weight:800;color:#d7b8ff;} QLabel#sub {color:#9e95b2;} QLabel#metric {font-size:25px;font-weight:700;color:#f4efff;} QGroupBox {border:1px solid #393147;border-radius:10px;margin-top:12px;padding:12px 8px 8px;font-weight:600;} QGroupBox::title {subcontrol-origin:margin;left:12px;padding:0 5px;color:#c4a0ff;} QFrame#tile {background:#1e192b;border:1px solid #393147;border-radius:10px;} QFrame#tile QLabel {background:transparent;} QPushButton {background:#2c243d;border:1px solid #4b3b65;border-radius:7px;padding:9px 13px;font-weight:600;} QPushButton:hover {background:#483260;} QPushButton#boost {background:#7839d0;border:1px solid #a36bff;font-size:15px;padding:12px;} QPushButton#boost:hover {background:#9052e6;} QPushButton:disabled {color:#776b85;background:#221e2b;} QComboBox,QLineEdit,QPlainTextEdit,QListWidget {background:#1b1725;border:1px solid #413550;border-radius:6px;padding:6px;selection-background-color:#6d36b7;} QProgressBar {border:0;background:#30273e;border-radius:3px;height:7px;text-align:center;} QProgressBar::chunk {background:#a26bfc;border-radius:3px;} QCheckBox {spacing:7px;} QCheckBox::indicator {width:16px;height:16px;}'''

class GPU:
    def __init__(self):
        self.n = None; self.handle = None; self.name = 'NVIDIA não disponível'
        try:
            import pynvml as n
            n.nvmlInit(); self.n = n
            # Choose NVIDIA GPU with most VRAM; selection shown in UI.
            handles = [n.nvmlDeviceGetHandleByIndex(i) for i in range(n.nvmlDeviceGetCount())]
            self.handle = max(handles, key=lambda h: n.nvmlDeviceGetMemoryInfo(h).total)
            name = n.nvmlDeviceGetName(self.handle)
            self.name = name.decode() if isinstance(name, bytes) else str(name)
        except Exception: pass
    def read(self):
        if self.handle is None: return None, 'Sem telemetria NVML'
        try:
            n,h = self.n,self.handle
            util = n.nvmlDeviceGetUtilizationRates(h).gpu
            temp = n.nvmlDeviceGetTemperature(h,n.NVML_TEMPERATURE_GPU)
            mem = n.nvmlDeviceGetMemoryInfo(h)
            return util, f'{temp} °C • VRAM {mem.used/1024**3:.1f}/{mem.total/1024**3:.1f} GB'
        except Exception: return None,'Telemetria indisponível'
    def close(self):
        if self.n:
            try: self.n.nvmlShutdown()
            except Exception: pass

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('Renowless FPS Booster | 1.1.2'); self.resize(1050,760)
        self.engine = Engine(ROOT/'session.json'); self.gpu = GPU(); self.results = {}; self.capture = None; self.capture_info = None; self.restore_warned = False; self.auto_last = None
        self.settings_path = ROOT/'settings.json'
        try: self.settings = json.loads(self.settings_path.read_text(encoding='utf-8'))
        except (OSError, ValueError): self.settings = {}
        w = QWidget(); self.setCentralWidget(w); layout = QVBoxLayout(w); layout.setContentsMargins(20,16,20,16); layout.setSpacing(10)
        header=QHBoxLayout(); left=QVBoxLayout(); brand=QLabel('⚡ RENOWLESS  /  FPS BOOSTER'); brand.setObjectName('brand'); left.addWidget(brand); sub=QLabel('PERFORMANCE ENGINE  •  WINDOWS  •  v1.1.2'); sub.setObjectName('sub'); left.addWidget(sub); header.addLayout(left,1); self.status=QLabel('● PRONTO'); header.addWidget(self.status); layout.addLayout(header)
        tiles=QHBoxLayout(); self.tiles={}
        for name in ['CPU','RAM','GPU','FPS MÉDIO']:
            frame=QFrame(); frame.setObjectName('tile'); v=QVBoxLayout(frame); v.addWidget(QLabel(name)); val=QLabel('—'); val.setObjectName('metric'); v.addWidget(val); detail=QLabel(''); detail.setWordWrap(True); v.addWidget(detail); bar=QProgressBar(); bar.setRange(0,100); bar.setTextVisible(False); v.addWidget(bar); bar.setVisible(name!='FPS MÉDIO'); self.tiles[name]=(val,detail,bar); tiles.addWidget(frame,1)
        layout.addLayout(tiles)
        g=QGroupBox('01  /  Jogo e perfil'); gl=QGridLayout(g)
        self.processes=QComboBox(); self.processes.setMinimumWidth(250); self.refresh_btn=QPushButton('Atualizar processos'); self.refresh_btn.clicked.connect(self.refresh)
        gl.addWidget(QLabel('Jogo em execução'),0,0); gl.addWidget(self.processes,0,1,1,2); gl.addWidget(self.refresh_btn,0,3)
        self.path=QLineEdit(self.settings.get('game_path','')); self.path.setPlaceholderText('Opcional: caminho exato do .exe para boost automático'); browse=QPushButton('Selecionar .exe'); browse.clicked.connect(self.browse_game); gl.addWidget(QLabel('Detecção automática'),1,0); gl.addWidget(self.path,1,1,1,2); gl.addWidget(browse,1,3)
        self.auto=QCheckBox('Ativar automaticamente ao detectar o executável'); self.gamemode=QCheckBox('Ativar preferência Modo de Jogo (Gaming/Extreme)'); self.gamemode.setChecked(True); gl.addWidget(self.auto,2,0,1,2); gl.addWidget(self.gamemode,2,2,1,2)
        self.profile=QComboBox(); self.profile.addItems(['Safe','Gaming','Extreme']); self.profile.setCurrentText(self.settings.get('profile','Gaming')); self.desc=QLabel(); self.desc.setWordWrap(True); self.profile.currentTextChanged.connect(self.update_desc); gl.addWidget(QLabel('Perfil'),3,0); gl.addWidget(self.profile,3,1); gl.addWidget(self.desc,3,2,1,2)
        self.bg=QListWidget(); self.bg.setMaximumHeight(78); self.bg.setToolTip('Marque somente aplicativos secundários. Nenhum processo é encerrado.'); gl.addWidget(QLabel('Apps secundários\n(Extreme)'),4,0); gl.addWidget(self.bg,4,1,1,3)
        self.boost=QPushButton('⚡ ATIVAR BOOST'); self.boost.setObjectName('boost'); self.boost.clicked.connect(self.activate); self.restore_btn=QPushButton('Restaurar configurações'); self.restore_btn.clicked.connect(self.restore); gl.addWidget(self.boost,5,0,1,3); gl.addWidget(self.restore_btn,5,3); layout.addWidget(g)
        shortcuts=QHBoxLayout(); graphics=QPushButton('Configurações gráficas do Windows'); graphics.clicked.connect(lambda: self.open_settings('ms-settings:display-advancedgraphics')); game_settings=QPushButton('Modo de Jogo do Windows'); game_settings.clicked.connect(lambda: self.open_settings('ms-settings:gaming-gamemode')); shortcuts.addWidget(graphics); shortcuts.addWidget(game_settings); layout.addLayout(shortcuts)
        bm=QGroupBox('02  /  Benchmark de FPS — PresentMon (opcional)'); bl=QGridLayout(bm)
        self.pm=QLineEdit(self.settings.get('presentmon',str(BASE/'tools'/'PresentMon.exe') if (BASE/'tools'/'PresentMon.exe').exists() else '')); self.pm.setPlaceholderText('Caminho do PresentMon CLI .exe'); pmb=QPushButton('Selecionar CLI'); pmb.clicked.connect(self.browse_pm); bl.addWidget(self.pm,0,0,1,3); bl.addWidget(pmb,0,3)
        self.duration=QComboBox(); self.duration.addItems(['15','30','60']); self.duration.setCurrentText('30'); self.stage=QComboBox(); self.stage.addItems(['Antes','Depois']); self.bench_btn=QPushButton('Medir FPS'); self.bench_btn.clicked.connect(self.benchmark); self.stop_btn=QPushButton('Cancelar'); self.stop_btn.clicked.connect(self.cancel_capture); self.stop_btn.setEnabled(False); bl.addWidget(self.duration,1,0); bl.addWidget(self.stage,1,1); bl.addWidget(self.bench_btn,1,2); bl.addWidget(self.stop_btn,1,3); self.comparison=QLabel('Faça duas capturas no mesmo cenário e com as mesmas configurações gráficas. Duração em segundos.'); self.comparison.setWordWrap(True); bl.addWidget(self.comparison,2,0,1,4); layout.addWidget(bm)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setMaximumBlockCount(500); layout.addWidget(self.log,1); self.note=QLabel('Sem overclock, alterações de tensão, encerramento de processos ou desativação de segurança.'); self.note.setWordWrap(True); self.note.setObjectName('sub'); layout.addWidget(self.note)
        self.update_desc(); self.refresh(); psutil.cpu_percent(); self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(1200)
        self.write('Pronto. GPU: '+self.gpu.name)
        if self.engine.active: self.write('Sessão anterior encontrada. Tentando restaurar.'); self.restore()
        self.sync(); self.tick()
    def open_settings(self, uri):
        try: os.startfile(uri)
        except OSError as e: self.write(str(e))
    def write(self,msg): self.log.appendPlainText(time.strftime('%H:%M:%S')+'  '+str(msg))
    def update_desc(self):
        p=self.profile.currentText(); self.desc.setText({'Safe':'Prioridade acima do normal.','Gaming':'Prioridade + energia + Modo de Jogo opcional.','Extreme':'Prioridade alta + Gaming + reduzir prioridade dos apps marcados.'}[p]); self.bg.setEnabled(p=='Extreme' and not self.engine.active)
    def refresh(self):
        old=self.processes.currentData(); checked={self.bg.item(i).data(Qt.UserRole) for i in range(self.bg.count()) if self.bg.item(i).checkState()==Qt.Checked}; self.processes.clear(); self.bg.clear(); self.processes.addItem('Selecione o processo real do jogo…',None)
        found=[]
        for p in psutil.process_iter(['pid','name']):
            if self.engine.b.eligible(p):
                try: found.append((p.name(),p.pid,p.create_time(),p.exe()))
                except (psutil.Error,OSError): pass
        for name,pid,created,exe in sorted(found,key=lambda a:a[0].lower()):
            identity=(pid,created,exe); label=f'{name}  •  PID {pid}'; self.processes.addItem(label,identity); item=QListWidgetItem(label); item.setData(Qt.UserRole,identity); item.setCheckState(Qt.Checked if identity in checked else Qt.Unchecked); self.bg.addItem(item)
        idx=self.processes.findData(old); self.processes.setCurrentIndex(max(0,idx))
    def browse_game(self):
        path,_=QFileDialog.getOpenFileName(self,'Executável real do jogo','','Executáveis (*.exe)')
        if path: self.path.setText(path); self.auto_last=None
    def browse_pm(self):
        path,_=QFileDialog.getOpenFileName(self,'PresentMon CLI','','Executáveis (*.exe)')
        if path: self.pm.setText(path)
    def save_settings(self):
        self.settings_path.write_text(json.dumps({'game_path':self.path.text(),'profile':self.profile.currentText(),'presentmon':self.pm.text()},indent=2),encoding='utf-8')
    def selected(self):
        data=self.processes.currentData()
        if not data: raise ValueError('Selecione o processo real do jogo.')
        pid,created,exe=data; p=psutil.Process(pid)
        if p.create_time()!=created or norm(p.exe())!=norm(exe): raise ValueError('Processo mudou. Atualize a lista.')
        return p
    def activate(self, pid=None):
        try:
            # Qt clicked emits bool; only internal auto detection passes PID.
            p=psutil.Process(pid) if type(pid) is int else self.selected()
            if self.profile.currentText()=='Extreme' and type(pid) is not int:
                if QMessageBox.question(self,'Extreme','Prioridade alta pode causar instabilidade em alguns jogos. Continuar?')!=QMessageBox.Yes: return
            bg=[]
            for i in range(self.bg.count()):
                item=self.bg.item(i)
                if item.checkState()!=Qt.Checked: continue
                bp,created,exe=item.data(Qt.UserRole)
                try:
                    proc=psutil.Process(bp)
                    if proc.create_time()==created and norm(proc.exe())==norm(exe): bg.append(bp)
                except (psutil.Error,OSError): pass
            self.write('Ativando '+self.profile.currentText()+' para '+p.name())
            for line in self.engine.start(p.pid,self.profile.currentText(),bg,self.gamemode.isChecked()): self.write(line)
            self.auto_last=(p.pid,p.create_time()); self.restore_warned=False
            self.save_settings()
        except Exception as e: self.write(e); QMessageBox.warning(self,'Boost',str(e))
        self.sync()
    def restore(self):
        self.auto.setChecked(False)
        try:
            for line in self.engine.restore(): self.write(line)
        except Exception as e: self.write('Erro de restauração: '+str(e))
        self.restore_warned=self.engine.active; self.sync()
    def sync(self):
        active=self.engine.active; self.status.setText('● BOOST ATIVO' if self.engine.data.get('target') else ('● RESTAURAÇÃO PENDENTE' if active else '● PRONTO')); self.status.setStyleSheet('color:'+('#b994ff' if active else '#a8d9bd'))
        for ctrl in [self.boost,self.profile,self.gamemode,self.refresh_btn,self.processes]: ctrl.setEnabled(not active and self.capture is None)
        self.restore_btn.setEnabled(active and self.capture is None); self.bg.setEnabled(not active and self.capture is None and self.profile.currentText()=='Extreme'); self.bench_btn.setEnabled(self.capture is None)
    def update_metric_tile(self,key,value,detail=''):
        label,sub,bar=self.tiles[key]; label.setText('—' if value is None else f'{value:.0f}%'); sub.setText(detail); bar.setValue(0 if value is None else int(value))
    def tick(self):
        m=psutil.virtual_memory(); self.update_metric_tile('CPU',psutil.cpu_percent(),f'{psutil.cpu_count()} threads lógicas'); self.update_metric_tile('RAM',m.percent,f'{m.used/1024**3:.1f}/{m.total/1024**3:.1f} GB'); u,d=self.gpu.read(); self.update_metric_tile('GPU',u,self.gpu.name+'\n'+d)
        if self.engine.data.get('target') and not self.engine.target_alive():
            self.write('Jogo encerrado. Restaurando automaticamente.'); keep=self.auto.isChecked(); self.restore(); self.auto.setChecked(keep and not self.engine.active)
        if self.auto.isChecked() and not self.engine.active and self.capture is None and self.path.text().strip():
            if self.profile.currentText()=='Extreme':
                self.auto.setChecked(False); self.write('Extreme requer ativação manual.'); return
            target=norm(self.path.text().strip())
            for p in psutil.process_iter(['exe','pid','create_time']):
                try:
                    if p.info['exe'] and norm(p.info['exe'])==target and self.engine.b.eligible(p) and (p.pid,p.create_time())!=self.auto_last:
                        self.auto_last=(p.pid,p.create_time()); self.activate(p.pid); break
                except (psutil.Error,OSError): pass
    def benchmark(self):
        try:
            exe=Path(self.pm.text().strip());
            if not exe.is_file() or exe.suffix.lower()!='.exe': raise ValueError('Selecione o executável oficial do PresentMon CLI 2.x.')
            t=self.engine.data.get('target'); p=psutil.Process(t['pid']) if t else self.selected()
            if t and p.create_time()!=t['created']: raise ValueError('O jogo foi encerrado.')
            duration=int(self.duration.currentText()); stage=self.stage.currentText(); out=ROOT/f'capture-{time.time_ns()}.csv'; self.capture_info=(out,stage,norm(p.exe()),duration,self.engine.data.get('target') is not None); self.cancelled=False
            self.capture=QProcess(self); self.capture.setProgram(str(exe.resolve())); self.capture.setArguments(['--process_id',str(p.pid),'--v1_metrics','--output_file',str(out),'--no_console_stats','--timed',str(duration),'--terminate_after_timed','--terminate_on_proc_exit','--session_name',f'Renowless-{os.getpid()}']); self.capture.finished.connect(self.capture_finished); self.capture.errorOccurred.connect(self.capture_error); self.capture.start(); self.stop_btn.setEnabled(True); self.write(f'Capturando {stage}: {p.name()} por {duration}s. Volte ao jogo.'); self.sync(); QTimer.singleShot((duration+20)*1000,lambda proc=self.capture: self.timeout_capture(proc))
        except Exception as e: self.write(e); QMessageBox.warning(self,'Benchmark',str(e))
    def timeout_capture(self, proc):
        if self.capture is proc: self.write('Tempo limite da captura excedido.'); self.cancel_capture()
    def capture_error(self,error):
        if self.capture and self.capture.state()==QProcess.NotRunning:
            self.write('Não foi possível iniciar o PresentMon: '+self.capture.errorString()); self.capture.deleteLater(); self.capture=None; self.stop_btn.setEnabled(False); self.sync()
    def cancel_capture(self):
        if self.capture: self.cancelled=True; self.capture.terminate(); QTimer.singleShot(1500,lambda proc=self.capture: proc.kill() if self.capture is proc else None)
    def capture_finished(self,code,status):
        proc=self.capture
        if proc is None: return
        stderr=bytes(proc.readAllStandardError()).decode(errors='replace').strip(); stdout=bytes(proc.readAllStandardOutput()).decode(errors='replace').strip(); self.capture=None; proc.deleteLater(); self.stop_btn.setEnabled(False); self.sync()
        out,stage,game,duration,boosted=self.capture_info
        try:
            if self.cancelled: self.write('Captura cancelada.'); return
            if code!=0: raise RuntimeError(f'PresentMon retornou {code}: {(stderr or stdout)[-800:]}')
            r=analyze_csv(out); r.update(game=game,duration=duration,boosted=boosted); self.results[stage]=r; self.tiles['FPS MÉDIO'][0].setText(f"{r['fps']:.1f}"); self.tiles['FPS MÉDIO'][1].setText(f"1% low {r['low']:.1f} • {r['ms']:.1f} ms"); self.write(f"{stage}: {r['fps']:.1f} FPS, 1% low {r['low']:.1f}, {r['frames']} frames. CSV: {out}")
            a,b=self.results.get('Antes'),self.results.get('Depois')
            if a and b and a['game']==b['game'] and a['duration']==b['duration'] and not a['boosted'] and b['boosted']:
                self.comparison.setText(f"Antes {a['fps']:.1f} FPS → Depois {b['fps']:.1f} FPS | Diferença: {(b['fps']/a['fps']-1)*100:+.1f}% | 1% low: {a['low']:.1f} → {b['low']:.1f}")
            else: self.comparison.setText('Último: '+stage+f" {r['fps']:.1f} FPS. Compare mesmo jogo/duração, Antes sem boost e Depois com boost.")
        except Exception as e: self.write('Benchmark falhou: '+str(e))
    def closeEvent(self,event):
        if self.capture:
            QMessageBox.information(self,'Captura ativa','Cancele a captura antes de fechar.'); event.ignore(); return
        if self.engine.active:
            self.restore()
            if self.engine.active and QMessageBox.question(self,'Backup pendente','Algumas alterações não puderam ser restauradas. Fechar mesmo assim? O backup será preservado.')!=QMessageBox.Yes: event.ignore(); return
        try: self.save_settings()
        except OSError: pass
        self.gpu.close(); event.accept()

def main():
    app=QApplication(sys.argv); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
    icon_path = Path(getattr(sys, '_MEIPASS', BASE)) / 'assets' / 'renowless.ico'
    if icon_path.is_file(): app.setWindowIcon(QIcon(str(icon_path)))
    if '--self-test' in sys.argv:
        if sys.platform != 'win32' or (ROOT/'session.json').exists() or (ROOT/'settings.json').exists(): return 1
        win = Main(); win.show(); QTimer.singleShot(500, win.close)
        return app.exec()
    if sys.platform!='win32': QMessageBox.warning(None,'Renowless','Este aplicativo requer Windows 10/11.'); return 1
    lock=QLockFile(str(ROOT/'app.lock')); lock.setStaleLockTime(0)
    if not lock.tryLock(100): QMessageBox.warning(None,'Renowless','Já existe uma instância em execução ou bloqueio não resolvido.'); return 1
    try: win=Main()
    except Exception as e: QMessageBox.critical(None,'Falha de inicialização',str(e)); return 1
    win.show(); return app.exec()
if __name__=='__main__': sys.exit(main())
