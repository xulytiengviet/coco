"""Coco Studio, desktop UI and loopback-only WAV/PCM service."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import threading
import time
import traceback
from urllib.parse import urlsplit
import uuid
import webbrowser

from speech import MODELS, ROOT, VOICES, SAMPLE, MODEL, IDS, THREADS, SR, options, Engine, Cancelled, ort, np, wave

DATA = Path(os.getenv('COCO_DATA', os.getenv('BREEZE_DATA', ROOT/'library'))).resolve()
JOBS = {}
LOCK = threading.Lock()
POOL = ThreadPoolExecutor(max_workers=1)
SLOTS = threading.BoundedSemaphore(12)
UID = r'[a-f0-9]{32}'
WEB = ROOT/'web'
ENGINE = None

def summary(uid):
    item = json.loads((DATA/(uid+'.json')).read_text('utf8'))
    item['has_srt']=bool(item.pop('cues',None))
    return {**item,'input':item['input'][:120]}

def history():
    items = []
    for f in DATA.glob('*.json'):
        if re.fullmatch(UID,f.stem) and f.with_suffix('.wav').is_file():
            try:
                items.append(summary(f.stem))
            except (OSError,ValueError,KeyError):
                pass
    return sorted(items,key=lambda i:i['created'],reverse=True)

def peaks(path):
    with wave.open(str(path),'rb') as wav:
        n = wav.getnframes()
        # Read in blocks to keep memory bounded for articles.
        step = max(1,(n+499)//500)
        result = []
        while raw:=wav.readframes(step):
            samples = np.frombuffer(raw,dtype='<i2')
            result.append(max(abs(int(samples.min())),abs(int(samples.max()))))
    return result

def update(uid,**fields):
    with LOCK:
        JOBS[uid].update(fields)

def render_job(uid,cfg):
    tmp = DATA/(uid+'.part')
    meta = DATA/(uid+'.tmp')
    def report(n,total):
        with LOCK:
            if JOBS[uid].get('cancel'):
                raise Cancelled()
            JOBS[uid].update(state='running',done=n,total=total)
    try:
        report(0,0)
        start = time.monotonic()
        cues=[]
        seconds = ENGINE.render(cfg,tmp,report,cues)
        cfg=dict(cfg,cues=cues,has_srt=True)
        item = dict(cfg,id=uid,seconds=round(seconds,3),created=datetime.now().astimezone().isoformat(),
                    elapsed=round(time.monotonic()-start,2),size=tmp.stat().st_size)
        meta.write_text(json.dumps(item,ensure_ascii=False),encoding='utf8')
        tmp.replace(DATA/(uid+'.wav'))
        meta.replace(DATA/(uid+'.json'))
        update(uid,state='ready',item=item)
    except Cancelled:
        update(uid,state='cancelled')
    except Exception as exc:
        traceback.print_exc()
        update(uid,state='error',error=str(exc) if isinstance(exc,ValueError) else 'Không thể tổng hợp. Kiểm tra dung lượng ổ đĩa và cửa sổ máy chủ.')
    finally:
        SLOTS.release()
        tmp.unlink(missing_ok=True)
        meta.unlink(missing_ok=True)

class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def headers_for(self,code,mime,size):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(size))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header('Cross-Origin-Resource-Policy','same-origin')

    def reply(self,data,code=200):
        raw = json.dumps(data,ensure_ascii=False).encode()
        self.headers_for(code,'application/json; charset=utf-8',len(raw))
        self.end_headers()
        self.wfile.write(raw)

    def send_path(self,path,pcm=False):
        mime = {'.wav':'audio/wav','.woff2':'font/woff2','.js':'text/javascript','.svg':'image/svg+xml',
                '.css':'text/css','.html':'text/html; charset=utf-8'}.get(path.suffix,'application/octet-stream')
        with path.open('rb') as f:
            size = os.fstat(f.fileno()).st_size
            start,end = 0,size-1
            request_range = self.headers.get('Range') if self.command=='GET' else None
            if request_range:
                m = re.fullmatch(r'bytes=(\d+)-(\d*)',request_range)
                if not m:
                    return self.reply({'error':'Range'},416)
                start,end = int(m[1]),min(end,int(m[2] or end))
                if start>end:
                    return self.reply({'error':'Range'},416)
            if pcm:
                start,mime = 44,'application/octet-stream'
            self.headers_for(206 if request_range else 200,mime,end-start+1)
            self.send_header('Accept-Ranges','bytes')
            if request_range:
                self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
            self.end_headers()
            f.seek(start)
            left = end-start+1
            while left>0:
                data = f.read(min(131072,left))
                if not data:
                    break
                self.wfile.write(data)
                left -= len(data)

    def route(self):
        port = self.server.server_port
        host = self.headers.get('Host')
        if host not in (f'127.0.0.1:{port}',f'localhost:{port}') or self.headers.get('Origin') not in (None,'http://'+host):
            return self.reply({'error':'Chỉ dùng từ máy cục bộ.'},403)
        p = urlsplit(self.path).path
        if self.command=='GET' and (m:=re.fullmatch('/api/srt/('+UID+')',p)):
            meta=json.loads((DATA/(m[1]+'.json')).read_text('utf8'))
            if not meta.get('cues'):
                raise FileNotFoundError
            def timestamp(ms):
                return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
            lines=[]
            for n,cue in enumerate(meta['cues'],1):
                lines.extend([str(n),timestamp(cue['start'])+' --> '+timestamp(cue['end']),cue['text'],''])
            data='\r\n'.join(lines).encode('utf-8-sig')
            self.headers_for(200,'application/x-subrip; charset=utf-8',len(data))
            self.send_header('Content-Disposition','attachment; filename="Coco-'+m[1]+'.srt"')
            self.end_headers()
            return self.wfile.write(data)
        if self.command=='GET':
            if p=='/api/config':
                return self.reply(dict(voices=VOICES,model=MODEL,models=MODELS,sample=SAMPLE,threads=THREADS,
                                       free=shutil.disk_usage(DATA).free,
                                       turbo_size=sum(t.stat().st_size for t in (ROOT/'turbo').glob('*') if t.is_file()),
                                       ort=ort.__version__,size=sum(t.stat().st_size for t in (ROOT/'onnx').glob('*.onnx'))))
            if p=='/v1/voices':
                return self.reply({'voices':VOICES})
            if p=='/api/history':
                return self.reply(history())
            if m:=re.fullmatch('/api/history/('+UID+')',p):
                return self.reply(json.loads((DATA/(m[1]+'.json')).read_text('utf8')))
            if m:=re.fullmatch('/api/jobs/('+UID+')',p):
                with LOCK:
                    status = JOBS.get(m[1],{}).copy()
                if status:
                    return self.reply(status)
                raise FileNotFoundError
            if m:=re.fullmatch(r'/(audio|peaks)/([a-z0-9_]+)(?:\.wav)?',p):
                key = m[2]
                if key in IDS:
                    file = ROOT/'samples'/(key+'.wav')
                elif re.fullmatch(UID,key):
                    file = DATA/(key+'.wav')
                else:
                    raise FileNotFoundError
                return self.reply(peaks(file)) if m[1]=='peaks' else self.send_path(file)
            file = (WEB/('index.html' if p=='/' else p[1:])).resolve()
            if file.is_relative_to(WEB) and file.is_file():
                return self.send_path(file)
        if self.command=='DELETE':
            if m:=re.fullmatch('/api/history/('+UID+')',p):
                (DATA/(m[1]+'.wav')).unlink()
                (DATA/(m[1]+'.json')).unlink(missing_ok=True)
                with LOCK:
                    JOBS.pop(m[1],None)
                return self.reply({'ok':True})
            if m:=re.fullmatch('/api/jobs/('+UID+')',p):
                with LOCK:
                    if m[1] not in JOBS:
                        raise FileNotFoundError
                    JOBS[m[1]]['cancel'] = True
                return self.reply({'ok':True})
        if self.command=='POST' and p in ('/api/jobs','/v1/audio/speech'):
            if self.headers.get_content_type()!='application/json':
                return self.reply({'error':'Cần Content-Type application/json.'},415)
            length = int(self.headers.get('Content-Length','0'))
            if not 0<length<=300000:
                return self.reply({'error':'Kích thước yêu cầu không hợp lệ.'},413)
            body = json.loads(self.rfile.read(length))
            cfg = options(body)
            if shutil.disk_usage(DATA).free < 32*1024*1024+len(cfg['input'])*12000:
                return self.reply({'error':'Ổ đĩa sắp đầy. Hãy dọn chỗ trống hoặc rút ngắn bài.'},507)
            fmt = body.get('response_format','wav')
            if fmt not in ('wav','pcm'):
                raise ValueError('Hỗ trợ wav hoặc pcm.')
            if not SLOTS.acquire(False):
                return self.reply({'error':'Hàng đợi đầy, vui lòng thử lại.'},429)
            if p=='/api/jobs':
                uid = uuid.uuid4().hex
                with LOCK:
                    for old in list(JOBS)[:-50]:
                        if JOBS[old]['state'] in ('ready','error','cancelled'):
                            del JOBS[old]
                    JOBS[uid] = dict(state='queued',done=0,total=0)
                POOL.submit(render_job,uid,cfg)
                return self.reply({'id':uid},202)
            try:
                with tempfile.TemporaryDirectory(dir=DATA) as folder:
                    path = Path(folder)/'speech.wav'
                    POOL.submit(ENGINE.render,cfg,path).result()
                    return self.send_path(path,pcm=fmt=='pcm')
            finally:
                SLOTS.release()
        raise FileNotFoundError

    def dispatch(self):
        try:
            self.route()
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
            pass
        except FileNotFoundError:
            self.reply({'error':'Không tìm thấy dữ liệu.'},404)
        except ValueError as exc:
            self.reply({'error':str(exc)},400)
        except Exception:
            traceback.print_exc()
            self.reply({'error':'Có lỗi khi xử lý. Xem cửa sổ máy chủ.'},500)

    do_GET = do_POST = do_DELETE = dispatch

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8880)
    parser.add_argument('--no-browser',action='store_true')
    args = parser.parse_args()
    DATA.mkdir(parents=True,exist_ok=True)
    print('Coco Studio | CPU | Loading ONNX...',flush=True)
    with Server(('127.0.0.1',args.port),Handler) as server:
        ENGINE = Engine()
        url = f'http://127.0.0.1:{server.server_port}/'
        print(url,' | Ctrl+C to stop',flush=True)
        if not args.no_browser:
            threading.Timer(.4,webbrowser.open,args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            with LOCK:
                for job in JOBS.values():
                    job['cancel'] = True
