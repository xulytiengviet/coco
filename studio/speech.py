"""Local Vietnamese speech engine adapted from Bambu Breeze's non-diffusion path."""
import json
import os
import re
import sys
import wave
import unicodedata
from pathlib import Path
import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'engine'))
from audio_tools import clean_edges, PAUSES
from text_tools import split_sentences
from may_kokoro.tokens import encode_ids

ort.disable_telemetry_events()
SR = 24000
MODEL = 'bambu-breeze-v1-onnx'
VOICES = json.loads((ROOT/'voices/voices.json').read_text('utf8'))
IDS = {v['id'] for v in VOICES}
MAX_TEXT = 20000
SAMPLE = 'Buổi sáng ở Hà Nội bắt đầu bằng tiếng chim trên những tán cây. Nắng nhẹ ghé qua ô cửa, đánh thức một ngày mới đầy cảm hứng.'
THREADS = max(1,min(16,int(os.getenv('BREEZE_THREADS',min(os.cpu_count() or 2,4)))))

def options(data):
    if not isinstance(data,dict):
        raise ValueError('Cần một đối tượng JSON.')
    text = data.get('input','')
    voice = data.get('voice',VOICES[0]['id'])
    if not isinstance(text,str) or not 1<=len(text)<=MAX_TEXT or not any(c.isalnum() for c in text):
        raise ValueError('Nhập câu có chữ hoặc số, tối đa 20.000 ký tự.')
    text = unicodedata.normalize('NFC',text.strip())
    if any(len(t)>150 for t in text.split()):
        raise ValueError('Có chuỗi dài hơn 150 ký tự liền nhau. Hãy tách chuỗi hoặc bỏ đường dẫn.')
    if not isinstance(voice,str) or voice not in IDS:
        raise ValueError('Mã giọng không hợp lệ.')
    if data.get('model',MODEL) not in (MODEL,'bambu'):
        raise ValueError('Chỉ hỗ trợ '+MODEL)
    speed = data.get('speed',1.0)
    pause = data.get('pause_ms',220)
    if type(speed) not in (int,float) or not 0.7<=speed<=1.4:
        raise ValueError('Tốc độ phải từ 0,7 đến 1,4.')
    if type(pause)!=int or not 0<=pause<=1500:
        raise ValueError('Khoảng nghỉ phải từ 0 đến 1500 ms.')
    return dict(input=text, voice=voice, speed=speed, pause_ms=pause)

def tokenize(text):
    # Split again after normalizing numbers, because a short digit string may expand.
    try:
        ids = encode_ids(text,'vi') if len(text)<=400 else None
    except ValueError as exc:
        raise ValueError('Không đọc được một đoạn văn. Hãy viết thành câu đầy đủ, bỏ ký hiệu lạ.') from exc
    if ids is not None and len(ids)<=340:
        if not any(i not in PAUSES for i in ids):
            raise ValueError('Đoạn văn chỉ có dấu câu.')
        yield ids
        return
    spaces = [m.start() for m in re.finditer(r'\s+',text)]
    if not spaces:
        raise ValueError('Cụm số hoặc từ quá dài. Hãy chèn khoảng trắng.')
    mid = min(spaces,key=lambda i: abs(len(text)/2-i))
    yield from tokenize(text[:mid].strip())
    yield from tokenize(text[mid:].strip())

class Cancelled(Exception):
    pass

class Engine:
    def __init__(self):
        settings = ort.SessionOptions()
        settings.intra_op_num_threads = THREADS
        settings.add_session_config_entry('session.intra_op.allow_spinning','0')
        settings.enable_cpu_mem_arena = False
        def session(part):
            path = ROOT/'onnx'/('bambu_'+part+'.onnx')
            return ort.InferenceSession(str(path),settings,providers=['CPUExecutionProvider'])
        self.bert,self.synth = session('bert'),session('synth')
        self.styles = {k:np.load(ROOT/'voices'/(k+'.npy'),allow_pickle=False).reshape(1,256).astype(np.float32) for k in IDS}

    def speak(self,ids,voice,speed):
        x = np.array([[0,*ids,0]],dtype=np.int64)
        bd = self.bert.run(None,{'input_ids':x})[0]
        y,frames = self.synth.run(None,dict(input_ids=x,bd=bd,style=self.styles[voice],speed=np.array([speed],np.float32)))
        y = y.astype(np.float32).reshape(-1)
        f = frames.flatten()[:x.shape[1]]
        if not len(y) or not np.isfinite(y).all() or f.sum()<=0:
            raise RuntimeError('Tín hiệu không hợp lệ.')
        y = clean_edges(y,f,ids,int(round(len(y)/f.sum())))
        return (np.clip(y,-1,1)*32767).astype('<i2').tobytes()

    def render(self,cfg,path,progress=lambda n,total: None):
        chunks = []
        for sentence in split_sentences(cfg['input'],max_tokens=215):
            if any(c.isalnum() for c in sentence):
                chunks.extend(tokenize(sentence))
        if not chunks:
            raise ValueError('Không có đoạn có thể đọc.')
        gap = bytes(cfg['pause_ms']*SR//1000*2)
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,SR,0,'NONE','NONE'))
            for n,ids in enumerate(chunks):
                progress(n,len(chunks))
                if n:
                    w.writeframesraw(gap)
                w.writeframesraw(self.speak(ids,cfg['voice'],cfg['speed']))
            progress(len(chunks),len(chunks))
            return w.getnframes()/SR
