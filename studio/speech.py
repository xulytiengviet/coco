"""Local Vietnamese speech engine adapted from Bambu Breeze's non-diffusion path."""
import json
import os
import re
import sys
import wave
import unicodedata
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import soxr
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'engine'))
from audio_tools import clean_edges, PAUSES
from text_tools import split_sentences
from may_kokoro.tokens import encode_ids

ort.disable_telemetry_events()
SR = 24000
MODEL = 'coco-v1-onnx'
TURBO = 'vieneu-v3-turbo'
MODELS = {MODEL:'Coco v1 ONNX', TURBO:'VieNeu-TTS v3 Turbo'}
VOICES = json.loads((ROOT/'voices/voices.json').read_text('utf8'))
for v in VOICES:
    v['model']=MODEL
COCO_IDS = {v['id'] for v in VOICES}
VOICES.extend(json.loads((ROOT/'voices/vieneu.json').read_text('utf8')))
BY_ID = {v['id']:v for v in VOICES}
IDS = {v['id'] for v in VOICES}
MAX_TEXT = 20000
SAMPLE = 'Buổi sáng ở Hà Nội bắt đầu bằng tiếng chim trên những tán cây. Nắng nhẹ ghé qua ô cửa, đánh thức một ngày mới đầy cảm hứng.'
THREADS = max(1,min(16,int(os.getenv('COCO_THREADS',os.getenv('BREEZE_THREADS',min(os.cpu_count() or 2,4))))))

def options(data):
    if not isinstance(data,dict):
        raise ValueError('Cần một đối tượng JSON.')
    text = data.get('input','')
    model = data.get('model')
    if model in ('bambu','bambu-breeze-v1-onnx'):
        model=MODEL
    voice = data.get('voice','vt_hai_dang' if model==TURBO else VOICES[0]['id'])
    if not isinstance(text,str) or not 1<=len(text)<=MAX_TEXT or not any(c.isalnum() for c in text):
        raise ValueError('Nhập câu có chữ hoặc số, tối đa 20.000 ký tự.')
    text = unicodedata.normalize('NFC',text.strip())
    if any(len(t)>150 for t in text.split()):
        raise ValueError('Có chuỗi dài hơn 150 ký tự liền nhau. Hãy tách chuỗi hoặc bỏ đường dẫn.')
    if not isinstance(voice,str) or voice not in IDS:
        raise ValueError('Mã giọng không hợp lệ.')
    if model is None:
        model=BY_ID[voice]['model']
    if model!=BY_ID[voice]['model']:
        raise ValueError('Giọng đọc không thuộc mô hình đã chọn.')
    dialogue=data.get('dialogue',False)
    if type(dialogue)!=bool:
        raise ValueError('dialogue phải là true hoặc false.')
    speed = data.get('speed',1.0)
    pause = data.get('pause_ms',220)
    if type(speed) not in (int,float) or not 0.7<=speed<=1.4:
        raise ValueError('Tốc độ phải từ 0,7 đến 1,4.')
    if type(pause)!=int or not 0<=pause<=1500:
        raise ValueError('Khoảng nghỉ phải từ 0 đến 1500 ms.')
    if model==TURBO and speed!=1:
        raise ValueError('VieNeu dùng tốc độ tự nhiên 1×.')
    return dict(input=text, voice=voice, model=model, speed=speed, pause_ms=pause, dialogue=dialogue)

def pieces(text):
    # Split again after normalizing numbers, because a short digit string may expand.
    try:
        ids = encode_ids(text,'vi') if len(text)<=400 else None
    except ValueError as exc:
        raise ValueError('Không đọc được một đoạn văn. Hãy viết thành câu đầy đủ, bỏ ký hiệu lạ.') from exc
    if ids is not None and len(ids)<=340:
        if not any(i not in PAUSES for i in ids):
            raise ValueError('Đoạn văn chỉ có dấu câu.')
        yield text,ids
        return
    spaces = [m.start() for m in re.finditer(r'\s+',text)]
    if not spaces:
        raise ValueError('Cụm số hoặc từ quá dài. Hãy chèn khoảng trắng.')
    mid = min(spaces,key=lambda i: abs(len(text)/2-i))
    yield from pieces(text[:mid].strip())
    yield from pieces(text[mid:].strip())

def tokenize(text):
    for _,ids in pieces(text):
        yield ids

def utterances(cfg):
    if not cfg['dialogue']:
        yield cfg['voice'],cfg['input']
        return
    names={v['name'].casefold():v['id'] for v in VOICES if v['model']==cfg['model']}
    for i,line in enumerate(cfg['input'].splitlines(),1):
        if not line.strip():
            continue
        who,sep,words=line.partition(':')
        speaker=names.get(who.strip().casefold())
        if not sep or not speaker or not any(c.isalnum() for c in words):
            raise ValueError(f'Dòng {i} cần tên giọng thuộc mô hình đã chọn, dấu hai chấm và lời thoại.')
        yield speaker,words.strip()

def chunks(cfg):
    for speaker,raw in utterances(cfg):
        if cfg['model']==TURBO:
            from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps
            sentences,_=normalize_to_chunks_v3_with_gaps(raw,max_chars=135)
            for s in sentences:
                if any(c.isalnum() for c in s):
                    yield speaker,s,None
        else:
            for sentence in split_sentences(raw,max_tokens=170):
                if any(c.isalnum() for c in sentence):
                    for part,ids in pieces(sentence):
                        yield speaker,part,ids

def pcm24(y,source_rate):
    """Band-limited resampling, bound edge silence, short fades and peak protection."""
    y=np.asarray(y,np.float32).reshape(-1)
    if not y.size or not np.isfinite(y).all():
        raise ValueError('Âm thanh không hợp lệ. Hãy kiểm tra lại câu đọc.')
    if source_rate!=SR:
        y=soxr.resample(y,source_rate,SR,quality='HQ')
    peak=float(np.max(np.abs(y)))
    if peak<0.0001 or not np.isfinite(peak):
        raise ValueError('Mô hình trả về đoạn im lặng. Hãy ghép thêm từ vào câu.')
    active=np.flatnonzero(np.abs(y)>peak*0.004)
    lo=max(0,active[0]-int(.075*SR))
    hi=min(len(y),active[-1]+int(.11*SR)+1)
    y=y[lo:hi].copy()
    n=min(len(y)//2,SR//200)
    if n:
        fade=np.linspace(0,1,n,dtype=np.float32)
        y[:n]*=fade
        y[-n:]*=fade[::-1]
    y*=min(1.,0.965/peak)
    return np.rint(y*32767).astype('<i2').tobytes()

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
        self.styles = {k:np.load(ROOT/'voices'/(k+'.npy'),allow_pickle=False).reshape(1,256).astype(np.float32) for k in COCO_IDS}
        self.turbo=None

    def speak(self,ids,voice,speed):
        x = np.array([[0,*ids,0]],dtype=np.int64)
        bd = self.bert.run(None,{'input_ids':x})[0]
        y,frames = self.synth.run(None,dict(input_ids=x,bd=bd,style=self.styles[voice],speed=np.array([speed],np.float32)))
        y = y.astype(np.float32).reshape(-1)
        f = frames.flatten()[:x.shape[1]]
        if not len(y) or not np.isfinite(y).all() or f.sum()<=0:
            raise RuntimeError('Tín hiệu không hợp lệ.')
        y = clean_edges(y,f,ids,int(round(len(y)/f.sum())))
        return pcm24(y,SR)

    def speak_turbo(self,text,voice):
        from turbo.runtime import OnnxV3LiteEngine
        from vieneu_utils.core_utils import strip_encoder_pad_frame
        if self.turbo is None:
            self.presets=json.loads((ROOT/'engine/turbo/voices.json').read_text('utf8'))['presets']
            self.turbo=OnnxV3LiteEngine(ROOT/'turbo',THREADS)
        preset=self.presets[BY_ID[voice]['name']]
        codes=strip_encoder_pad_frame(np.asarray(preset['codes'],dtype=np.int64))
        audio=self.turbo.infer(text=text,ref_codes=codes,speaker_emb=preset['speaker_emb'],max_new_frames=550)
        return pcm24(audio,self.turbo.SAMPLE_RATE)

    def render(self,cfg,path,progress=lambda n,total:None,cues=None):
        parts=list(chunks(cfg))
        if not parts:
            raise ValueError('Không có đoạn có thể đọc.')
        gap=bytes(cfg['pause_ms']*SR//1000*2)
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,SR,0,'NONE','NONE'))
            for n,(voice,text,ids) in enumerate(parts):
                progress(n,len(parts))
                if n:
                    w.writeframesraw(gap)
                start=w.getnframes()
                pcm=self.speak_turbo(text,voice) if ids is None else self.speak(ids,voice,cfg['speed'])
                w.writeframesraw(pcm)
                if cues is not None:
                    cues.append(dict(start=round(start*1000/SR),end=round(w.getnframes()*1000/SR),text=text,voice=voice))
            progress(len(parts),len(parts))
            return w.getnframes()/SR
