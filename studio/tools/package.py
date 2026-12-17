"""Build Windows portable and source ZIPs. Run on Python 3.12 with requirements.txt + onnx==1.20.0."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile

from quantize import HASHES, build

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
REV = '2f62f42fdd979fb9fce718de0e8fcafeee449056'
EMBED = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
WHEELS = {
    'tokenizers-0.21.4-cp39-abi3-win_amd64.whl':'475d807a5c3eb72c59ad9b5fcdb254f6e17f53dfcbb9903233b0dfa9c943b597',
    'soxr-0.5.0.post1-cp312-abi3-win_amd64.whl':'b1be9fee90afb38546bdbd7bde714d1d9a8c5a45137f97478a83b65e7f3146f6',
    'numpy-2.2.6-cp312-cp312-win_amd64.whl':'c1f9540be57940698ed329904db803cf7a402f3fc200bfe599334c9bd84a40b2',
    'sea_g2p-0.11.0-cp310-abi3-win_amd64.whl':'95a98817b2c7a545345e97c400c0b85c0fc591d195996fe1654aefab36769d23',
    'onnxruntime-1.23.2-cp312-cp312-win_amd64.whl':'25de5214923ce941a3523739d34a520aac30f21e631de53bba9174dc9c004435',
    'msvc_runtime-14.51.36231-cp312-cp312-win_amd64.whl':'89f70d1a37bb64164cdb09d02dd82d6b1400e1310be2995b4ed5a9f23efe2222',
}

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def fetch(url, path, expected):
    if not path.exists():
        with urllib.request.urlopen(url, timeout=180) as response, path.open('wb') as f:
            shutil.copyfileobj(response,f)
    if digest(path)!=expected:
        raise ValueError('SHA-256 mismatch for '+path.name)
    return path

def prepare_models(temp):
    if not all((ROOT/'onnx'/('bambu_'+key+'.onnx')).is_file() for key in HASHES):
        for part,expected in HASHES.items():
            file = 'bambu_'+part+'.onnx'
            fetch(f'https://huggingface.co/Achilles822/bambu-breeze/resolve/{REV}/onnx/{file}',temp/file,expected)
        build(temp,ROOT/'onnx')
    (ROOT/'turbo').mkdir(exist_ok=True)
    for file,info in json.loads((ROOT/'turbo-assets.json').read_text('utf8')).items():
        fetch(info['url'],ROOT/'turbo'/file,info['sha'])
    subprocess.run([sys.executable,'-B',str(ROOT/'verify.py'),'--all'],check=True)

def windows(runtime, temp):
    with zipfile.ZipFile(fetch(EMBED,temp/'python.zip','4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3')) as z:
        z.extractall(runtime)
    (runtime/'python312._pth').write_bytes(b'python312.zip\r\n.\r\n..\r\nLib\\site-packages\r\n')
    for name,expected in WHEELS.items():
        package,version = name.split('-')[:2]
        with urllib.request.urlopen(f'https://pypi.org/pypi/{package}/{version}/json',timeout=30) as r:
            url = next(x['url'] for x in json.load(r)['urls'] if x['filename']==name)
        with zipfile.ZipFile(fetch(url,temp/name,expected)) as z:
            for entry in z.namelist():
                if package=='msvc_runtime':
                    if '/Scripts/' in entry and Path(entry).name.startswith(('msvcp','vcruntime')) and entry.endswith('.dll'):
                        (runtime/Path(entry).name).write_bytes(z.read(entry))
                    elif entry.endswith('/licenses/LICENSE'):
                        (runtime/'msvc-license.txt').write_bytes(z.read(entry))
                elif 'tests' not in Path(entry).parts and not entry.endswith('.whl') and not entry.startswith(tuple('onnxruntime/'+n+'/' for n in ['backend','datasets','quantization','tools','transformers'])):
                    z.extract(entry, runtime/'Lib/site-packages')

def pack(temp):
    DIST.mkdir(exist_ok=True)
    paths=[]
    for target in ['Source','Windows-x64']:
        archive = DIST/f'Coco-Studio-{target}.zip'
        paths.append(archive)
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            for name in ['engine','licenses','onnx','turbo','turbo-assets.json','samples','tools','voices','web','app.py','speech.py','verify.py','assets.json','requirements.txt','README.md','LICENSE','NOTICE.txt','START.bat','CHECK.bat','runtime']:
                if target=='Source' and name in ('runtime','START.bat','CHECK.bat'):
                    continue
                src = temp/name if name=='runtime' else ROOT/name
                for f in sorted(src.rglob('*')) if src.is_dir() else [src]:
                    if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc':
                        z.write(f,'Coco/'+str(f.relative_to(src.parent)))
        with zipfile.ZipFile(archive) as z:
            assert not z.testzip()
            assert len([n for n in z.namelist() if n.endswith('.onnx')])==7
    for src,name in [('Coco-3-giong.wav','Coco-3-giong.wav'),('dashboard.png','Coco-Studio.png')]:
        paths.append(DIST/name)
        shutil.copyfile(ROOT.parent/'site'/src,paths[-1])
    (DIST/'SHA256SUMS.txt').write_text(''.join(digest(p)+'  '+p.name+'\n' for p in paths))

if __name__=='__main__':
    with TemporaryDirectory() as folder:
        temp=Path(folder)
        prepare_models(temp)
        windows(temp/'runtime',temp)
        pack(temp)
