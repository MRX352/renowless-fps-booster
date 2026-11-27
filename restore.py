import os
from pathlib import Path
from PySide6.QtCore import QCoreApplication, QLockFile
from engine import Engine
if os.name != 'nt': raise SystemExit('Windows necessario.')
app = QCoreApplication([])
root = Path(os.environ['LOCALAPPDATA'])/'Renowless'/'FPSBooster'
root.mkdir(parents=True,exist_ok=True)
lock = QLockFile(str(root/'app.lock')); lock.setStaleLockTime(0)
if not lock.tryLock(100): raise SystemExit('Feche o Renowless primeiro.')
engine=Engine(root/'session.json')
for msg in engine.restore(): print(msg)
raise SystemExit(1 if engine.active else 0)
