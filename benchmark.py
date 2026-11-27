import csv
import math
from collections import defaultdict

def analyze_csv(path):
    streams = defaultdict(list)
    with open(path, encoding='utf-8-sig', errors='replace', newline='') as f:
        for row in csv.DictReader(f):
            r = {k.strip().lower(): v for k,v in row.items() if k is not None}
            try: ms = float(r.get('msbetweenpresents', ''))
            except (ValueError, TypeError): continue
            if math.isfinite(ms) and 0 < ms < 10000:
                streams[(r.get('processid',''), r.get('swapchainaddress',''))].append(ms)
    if not streams: raise ValueError('Nenhum frame válido. Verifique se o jogo está renderizando e se a captura tem permissão.')
    samples = max(streams.values(), key=len)
    if len(samples) < 30: raise ValueError('Amostras insuficientes (menos de 30 frames).')
    slow = sorted(samples, reverse=True)[:max(1, math.ceil(len(samples)*0.01))]
    return {'fps': 1000*len(samples)/sum(samples), 'low': 1000*len(slow)/sum(slow), 'frames': len(samples), 'ms': sum(samples)/len(samples)}
