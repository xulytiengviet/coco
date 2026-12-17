"""Run with python -B verify.py [--all] to test local files and inference."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import wave

def offline(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.sendto'):
        raise PermissionError('Network disabled during self-test')
sys.addaudithook(offline)

from speech import Engine, ROOT, VOICES, options, np, SR, tokenize
checksums = json.loads((ROOT/'assets.json').read_text('utf8'))
for name,digest in checksums.items():
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
        raise ValueError('Asset mismatch: '+name)
if len(VOICES)!=10 or len(set(v['id'] for v in VOICES))!=10:
    raise ValueError('Voice inventory mismatch')
for v in VOICES:
    with wave.open(str(ROOT/'samples'/(v['id']+'.wav'))) as w:
        assert w.getparams()[:3]==(1,2,SR) and w.getnframes()>SR
engine=Engine()
for session in (engine.bert,engine.synth):
    assert session.get_providers()==['CPUExecutionProvider']
assert not any(x.startswith('torch') for x in sys.modules)
assert max(map(len,tokenize('Hôm nay trời rất đẹp, '*100)))<=340
print('OK | CPU | 2 ONNX | 10 voices | 10 samples',flush=True)
with TemporaryDirectory() as folder:
    for v in (VOICES if '--all' in sys.argv else VOICES[:1]):
        path=Path(folder)/'output.wav'
        cfg=options(dict(input='Chào bạn, chúc bạn một ngày thật vui vẻ.',voice=v['id']))
        dur=engine.render(cfg,path)
        with wave.open(str(path)) as w:
            assert w.getparams()[:3]==(1,2,SR)
            data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
            assert data.std()>50 and dur>0.4
        print('OK',v['id'],round(dur,2),'seconds',flush=True)
print('PASS')
