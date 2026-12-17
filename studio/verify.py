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
    with (ROOT/name).open('rb') as source:
        actual=hashlib.file_digest(source,'sha256').hexdigest()
    if actual!=digest:
        raise ValueError('Asset mismatch: '+name)
if len(VOICES)!=35 or len(set(v['id'] for v in VOICES))!=35:
    raise ValueError('Voice inventory mismatch')
for v in VOICES:
    with wave.open(str(ROOT/'samples'/(v['id']+'.wav'))) as w:
        assert w.getparams()[:3]==(1,2,SR) and w.getnframes()>SR
engine=Engine()
for session in (engine.bert,engine.synth):
    assert session.get_providers()==['CPUExecutionProvider']
assert not any(x.startswith('torch') for x in sys.modules)
assert max(map(len,tokenize('Hôm nay trời rất đẹp, '*100)))<=340
print('OK | CPU | 2 engines | 35 voices | 35 samples',flush=True)
with TemporaryDirectory() as folder:
    for v in (VOICES if '--all' in sys.argv else [VOICES[0],VOICES[10]]):
        path=Path(folder)/'output.wav'
        cfg=options(dict(input='Chào bạn, chúc bạn một ngày thật vui vẻ.',voice=v['id']))
        dur=engine.render(cfg,path)
        with wave.open(str(path)) as w:
            assert w.getparams()[:3]==(1,2,SR)
            data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
            assert data.std()>50 and dur>0.4
        print('OK',v['id'],round(dur,2),'seconds',flush=True)
from speech import pcm24
for frequency in [1000,16000]:
    source=np.sin(2*np.pi*frequency*np.arange(48000)/48000).astype(np.float32)
    result=np.frombuffer(pcm24(source,48000),dtype='<i2')
    assert len(result)==24000
    if frequency==1000:
        assert np.argmax(abs(np.fft.rfft(result)))==frequency
    else:
        assert result[250:-250].std()<10
assert not any(x.startswith('torch') for x in sys.modules)
print('PASS')
