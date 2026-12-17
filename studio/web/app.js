'use strict';
const $ = id => document.getElementById(id);
const all = sel => [...document.querySelectorAll(sel)];
const icon = name => '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">'+icons[name]+'</svg>';
all('[data-i]').forEach(el=>el.outerHTML=icon(el.dataset.i));
$('ribbon').innerHTML=Array.from({length:16},(_,i)=>'<path d="M-10 '+(6+i*3)+' C65 '+(93-i*4)+' 103 '+(-39+i*5)+' 157 '+(22+i)+' S220 '+(12+i)+' 245 5" stroke="#8d6bf7" opacity=".35" stroke-width=".8" fill="none"/>').join('');
const audio=$('audio'), sampleAudio=new Audio(), wave=$('wave');
const names={
 studio:['Phòng thu','Chuyển văn bản tiếng Việt thành giọng nói.'],
 voices:['Kho giọng đọc','Nghe thử 35 giọng từ hai mô hình. Chọn một giọng để trở về phòng thu.'],
 history:['Lịch sử','Nghe lại, tải xuống hoặc dùng lại nội dung đã tạo trên máy này.'],
 api:['API cục bộ','Kết nối trợ lý ảo hoặc ứng dụng đọc sách với Coco.'],
 system:['Mô hình','Thông tin phiên bản và cấu hình đang chạy.']
};
let config,voice,library=[],current,peaks=[],preview,job,notice,timer;
const format=n=>n.toLocaleString('vi-VN');
const clock=val=>{let t=Math.floor(val||0);return [Math.floor(t/60),t%60].map(n=>String(n).padStart(2,'0')).join(':')};
const getVoice=id=>config.voices.find(v=>v.id===id);
const face=v=>v.id.startsWith('vt_')?'<span class="initials '+v.gender+'">'+v.name.split(' ').map(w=>w[0]).slice(-2).join('')+'</span>':'<img src="/faces/'+v.id+'.svg" alt="">';
const escapeHTML=str=>{const span=document.createElement('span');span.textContent=str;return span.innerHTML};
function toast(msg){
 clearTimeout(notice);$('toast').textContent=msg;$('toast').hidden=false;
 notice=setTimeout(()=>$('toast').hidden=true,4200);
}
async function api(path,method='GET',data){
 let res;
 try{res=await fetch(path,{method,headers:data?{'Content-Type':'application/json'}:{},body:data?JSON.stringify(data):undefined});}
 catch{ $('status').textContent='Mất kết nối';throw Error('Không thể kết nối. Kiểm tra cửa sổ máy chủ Coco.'); }
 const val=await res.json();
 if(!res.ok)throw Error(val.error||'Không thể xử lý.');
 $('status').innerHTML='<span class="dot"></span>Chạy cục bộ';
 return val;
}
window.addEventListener('unhandledrejection',e=>toast(e.reason.message));
function tab(id){
 stopPreview();audio.pause();
 all('.page').forEach(el=>el.hidden=el.id!==id);
 all('[data-tab]').forEach(el=>el.classList.toggle('active',el.dataset.tab===id));
 [$('title').textContent,$('subtitle').textContent]=names[id];
 if(id==='history')refresh();
 if(id==='studio')draw();
 window.scrollTo(0,0);
}
all('[data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
$('help').onclick=()=>$('guide').showModal();
$('close').onclick=()=>$('guide').close();
$('all').onclick=()=>{
 $('findVoice').value=$('gender').value=$('region').value='';
 $('filterModel').value=voice.model;voiceCards();tab('voices');
};
$('showhistory').onclick=()=>tab('history');
function controls(){
 for(const id of ['speed','pause']){
  const el=$(id);
  el.style.setProperty('--percent',100*(+el.value-el.min)/(el.max-el.min)+'%');
 }
 $('rate').textContent=(+$('speed').value).toFixed(2).replace('.',',')+'×';
 $('gap').textContent=format(+$('pause').value)+' ms';
}
$('speed').oninput=$('pause').oninput=controls;
$('reset').onclick=()=>{$('speed').value=1;$('pause').value=220;controls()};
function count(){
 $('count').textContent=format($('text').value.length)+' / 20.000 ký tự';
}
$('text').oninput=count;
function replaceText(str){
 if(str.length>20000){toast('Tệp dài hơn 20.000 ký tự. Hãy chia thành nhiều phần.');return false}
 if($('text').value.trim() && $('text').value!==config.sample && $('text').value!==str && !confirm('Thay nội dung đang soạn?'))return false;
 $('text').value=str;count();return true;
}
$('clear').onclick=()=>{if(replaceText(''))$('text').focus()};
let dialogue=false;
const isTurbo=()=>voice.model==='vieneu-v3-turbo';
function exampleText(){
 if(!dialogue)return config.sample;
 const [first,second]=config.voices.filter(v=>v.model===voice.model);
 return first.name+': Chào bạn, hôm nay chúng ta sẽ đi đâu?\n'+second.name+': Mình cùng đi dạo bên hồ nhé!';
}
function mode(on){
 dialogue=on;
 $('solo').classList.toggle('active',!on);
 $('podcast').classList.toggle('active',on);
 $('roles').hidden=!on;
 $('text').placeholder=on?'Tên giọng: Lời thoại, mỗi vai một dòng…':'Nhập hoặc dán văn bản tiếng Việt tại đây…';
}
function changeMode(on){
 const wasSample=$('text').value===exampleText()||!$('text').value.trim();
 mode(on);
 if(wasSample){$('text').value=exampleText();count()}
}
$('solo').onclick=()=>changeMode(false);
$('podcast').onclick=()=>changeMode(true);
function insert(value){
 const t=$('text');
 if(t.value.length+value.length-(t.selectionEnd-t.selectionStart)>20000)return toast('Nội dung vượt quá 20.000 ký tự.');
 t.setRangeText(value,t.selectionStart,t.selectionEnd,'end');t.focus();count();
}
$('addRole').onclick=()=>{
 const t=$('text');t.setSelectionRange(t.value.length,t.value.length);
 insert((t.value&&!t.value.endsWith('\n')?'\n':'')+voice.name+': ');
};
all('#emotions button').forEach(b=>b.onclick=()=>insert(' '+b.textContent+' '));
$('sample').onclick=()=>replaceText(exampleText());
function choose(next){
 const wasSample=$('text').value===exampleText();
 stopPreview();voice=next;
 if(wasSample){$('text').value=exampleText();count()}
 voiceCards();
 if(!current||current.sample)loadTrack({voice:voice.id,sample:true});
 if($('studio').hidden)tab('studio');
}
$('model').onchange=()=>choose(config.voices.find(v=>v.model===$('model').value));
$('import').onclick=()=>$('file').click();
$('file').onchange=async()=>{
 const file=$('file').files[0];$('file').value='';
 if(!file)return;
 if(file.size>100000||!/[.](txt|md)$/i.test(file.name))return toast('Chọn tệp TXT hoặc MD tối đa 20.000 ký tự.');
 try{replaceText(new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer()))}
 catch{toast('Hãy lưu tệp với bảng mã UTF-8.')}
};
function stopPreview(){
 sampleAudio.pause();preview=null;
 all('.preview').forEach(b=>{b.innerHTML=icon('play');b.classList.remove('playing')});
}
sampleAudio.onended=stopPreview;
function voiceCards(){
 const list=config.voices.filter(v=>v.model===voice.model);
 $('model').value=voice.model;
 $('currentModel').textContent=config.models[voice.model];
 $('allCount').textContent='Tất cả ('+list.length+')';
 $('tempo').hidden=isTurbo();$('natural').hidden=!isTurbo();$('emotions').hidden=!isTurbo();
 if(isTurbo())$('speed').value=1;
 controls();
 $('addRole').textContent='+ Thêm vai '+voice.name;
 const featured=list.slice(0,3);
 if(!featured.includes(voice))featured[2]=voice;
 const filtered=config.voices.filter(v=>v.name.toLowerCase().includes($('findVoice').value.trim().toLowerCase())&&(!$('filterModel').value||v.model===$('filterModel').value)&&(!$('gender').value||$('gender').value===v.gender)&&(!$('region').value||$('region').value===v.region));
 for(const [id,voices] of [['featured',featured],['catalog',filtered]]){
  $(id).innerHTML=voices.map(v=>'<div class="voice '+(v===voice?'selected':'')+'"><button aria-pressed="'+(v===voice)+'" class="pick" data-voice="'+v.id+'">'+face(v)+'<span><strong>'+v.name+(v===voice?' '+icon('check'):'')+'</strong><small>'+v.label.replace(', ',' · ')+(id==='catalog'?' · '+(v.model===config.model?'Coco':'VieNeu'):'')+'</small></span></button><button class="preview" title="Nghe thử '+v.name+'" aria-label="Nghe thử '+v.name+'" data-preview="'+v.id+'">'+icon('play')+'</button></div>').join('');
 }
 if(!filtered.length)$('catalog').innerHTML='<div class="empty">Không tìm thấy giọng phù hợp.</div>';
 all('.pick').forEach(b=>b.onclick=()=>choose(getVoice(b.dataset.voice)));
 all('.preview').forEach(b=>b.onclick=async()=>{
  const key=b.dataset.preview,was=preview===key;
  stopPreview();audio.pause();
  if(was)return;
  preview=key;sampleAudio.src='/audio/'+key+'.wav';
  b.classList.add('playing');b.innerHTML=icon('pause');
  try{await sampleAudio.play()}catch(e){if(e.name!=='AbortError'){stopPreview();toast('Không thể phát mẫu.')} }
 });
 $('example').textContent='import json, urllib.request\n\nurl = "'+location.origin+'/v1/audio/speech"\ndata = '+JSON.stringify({model:voice.model,input:'Chào bạn, hôm nay bạn muốn nghe tin gì?',voice:voice.id,speed:1,response_format:'wav'},null,4)+'\nreq = urllib.request.Request(url, json.dumps(data).encode(),\n                             {"Content-Type": "application/json"})\nwith urllib.request.urlopen(req) as res, open("coco.wav", "wb") as f:\n    f.write(res.read())';
}
$('copy').onclick=async()=>{await navigator.clipboard.writeText($('example').textContent);toast('Đã sao chép ví dụ Python.')};
$('findVoice').oninput=$('filterModel').onchange=$('gender').onchange=$('region').onchange=()=>{stopPreview();voiceCards()};
function draw(){
 const width=wave.clientWidth,h=wave.clientHeight;
 if(!width||!h)return;
 const dpr=window.devicePixelRatio||1;
 wave.width=width*dpr;wave.height=h*dpr;
 const ctx=wave.getContext('2d');ctx.scale(dpr,dpr);
 const pct=audio.currentTime/audio.duration||0;
 const bars=Math.floor(width/4), max=Math.max(...peaks,1);
 for(let i=0;i<bars;i++){
  const slice=peaks.slice(Math.floor(i*peaks.length/bars),Math.ceil((i+1)*peaks.length/bars));
  const height=Math.max(3,Math.pow(Math.max(0,...slice)/max,.68)*(h-3));
  ctx.fillStyle=i/bars<pct?'#5830db':'#ad96fa';ctx.beginPath();
  ctx.roundRect(i*4,(h-height)/2,2.5,height,1.25);ctx.fill();
 }
 wave.setAttribute('aria-valuenow',Math.round(pct*100));
 $('elapsed').textContent=clock(audio.currentTime);
 $('duration').textContent=clock(audio.duration);
}
wave.onclick=e=>{if(audio.duration)audio.currentTime=e.offsetX/wave.clientWidth*audio.duration};
wave.onkeydown=e=>{if(audio.duration&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();audio.currentTime+=e.key==='ArrowLeft'?-3:3}};
new ResizeObserver(draw).observe(wave);
audio.ontimeupdate=audio.onloadedmetadata=draw;
audio.onplay=()=>{$('play').innerHTML=icon('pause');$('play').ariaLabel='Tạm dừng'};
audio.onpause=()=>{$('play').innerHTML=icon('play');$('play').ariaLabel='Phát âm thanh'};
$('play').onclick=async()=>{stopPreview();if(audio.paused)await audio.play();else audio.pause()};
function loadTrack(item){
 stopPreview();audio.pause();current=item;
 const key=item.id||item.voice,v=getVoice(item.voice);
 $('track').textContent=item.sample?'Bản nghe thử':'Bản thu';
 $('speaker').innerHTML=face(v)+(item.dialogue?'Hội thoại':v.name);
 $('srt').hidden=!item.has_srt;
 if(item.has_srt)$('srt').href='/api/srt/'+item.id;
 audio.src='/audio/'+key+'.wav';
 $('save').href=audio.src;$('save').download='Coco-'+v.id+'-'+(item.id||'mau')+'.wav';
 peaks=[];draw();
 api('/peaks/'+key).then(data=>{if(current===item){peaks=data;draw()}});
}
function record(item){
 const v=getVoice(item.voice),url='/audio/'+item.id+'.wav';
 return '<div class="record" data-record="'+item.id+'">'+face(v)+'<div><strong>'+escapeHTML(item.input)+'</strong><p>'+v.name+' · '+clock(item.seconds)+' · '+(item.dialogue?'Hội thoại · ':'')+config.models[v.model]+' · '+new Date(item.created).toLocaleString('vi-VN')+'</p></div><button title="Phát bản thu" aria-label="Phát bản thu" class="listen">'+icon('play')+'</button><button title="Dùng lại nội dung" aria-label="Dùng lại nội dung" class="reuse">'+icon('pencil-line')+'</button><a title="Tải WAV" aria-label="Tải WAV" href="'+url+'" download="Coco-'+item.id+'.wav">'+icon('download')+'</a><button class="remove" aria-label="Xóa bản thu" title="Xóa bản thu">'+icon('trash-2')+'</button></div>';
}
function records(){
 const q=$('search').value.trim().toLowerCase();
 const empty='<div class="empty">'+icon('inbox')+'Bản thu của bạn sẽ xuất hiện ở đây.</div>';
 $('recent').innerHTML=library.slice(0,3).map(record).join('')||empty;
 $('records').innerHTML=library.filter(v=>(getVoice(v.voice).name+' '+v.input).toLowerCase().includes(q)).map(record).join('')||(q?'<div class="empty">Không tìm thấy bản thu.</div>':empty);
 all('[data-record]').forEach(row=>{
  const uid=row.dataset.record,link='/api/history/'+uid;
  row.querySelector('.remove').onclick=async()=>{
   if(!confirm('Xóa vĩnh viễn bản thu và nội dung này khỏi lịch sử?'))return;
   if(current.id===uid)loadTrack({sample:true,voice:voice.id});
   await api(link,'DELETE');await refresh();
  };
  row.querySelector('.listen').onclick=async()=>{
   const item=library.find(v=>v.id===uid);
   tab('studio');loadTrack(item);$('player').scrollIntoView({block:'nearest'});await audio.play();
  };
  row.querySelector('.reuse').onclick=async()=>{
   const item=await api(link);
   if(!replaceText(item.input))return;
   mode(!!item.dialogue);voice=getVoice(item.voice);$('speed').value=item.speed;$('pause').value=item.pause_ms;
   controls();voiceCards();tab('studio');loadTrack(item);
  };
 });
}
async function refresh(){library=await api('/api/history');records()}
$('search').oninput=records;
function busy(on){
 $('generate').disabled=on;$('progress').hidden=!on;
 $('generate').innerHTML=icon('audio-lines')+(on?'Đang tạo giọng nói…':'Tạo giọng nói <kbd>Ctrl ↵</kbd>');
}
async function poll(){
 const state=await api('/api/jobs/'+job);
 const {total,done}=state;
 if(state.state==='ready'){
  busy(false);job=null;sessionStorage.removeItem('job');loadTrack(state.item);
  toast('Đã tạo bản thu dài '+format(state.item.seconds)+' giây trong '+format(state.item.elapsed)+' giây.');
  if(!$('studio').hidden && innerWidth<791)$('player').scrollIntoView({block:'nearest',behavior:'smooth'});
  await refresh();return;
 }
 if(['error','cancelled'].includes(state.state)){
  toast(state.error||'Đã hủy tác vụ.');busy(false);job=null;sessionStorage.removeItem('job');return;
 }
 $('stage').textContent=total?'Đang đọc đoạn '+Math.min(done+1,total)+' / '+total:state.state==='queued'?'Đang chờ CPU…':'Đang xử lý văn bản…';
 $('progress').querySelector('progress').value=total?100*done/total:0;
 timer=setTimeout(()=>poll().catch(failed),600);
}
function failed(err){clearTimeout(timer);busy(false);job=null;sessionStorage.removeItem('job');toast(err.message)}
$('generate').onclick=async()=>{
 if(!voice||$('generate').disabled)return;
 const input=$('text').value;
 if(!input.trim())return toast('Hãy nhập nội dung cần đọc.');
 stopPreview();audio.pause();busy(true);$('stage').textContent='Đang chuẩn bị…';$('progress').querySelector('progress').value=0;
 try{
  const result=await api('/api/jobs','POST',{input,dialogue,model:voice.model,voice:voice.id,speed:+$('speed').value,pause_ms:+$('pause').value});
  job=result.id;sessionStorage.setItem('job',job);await poll();
 }catch(err){failed(err)}
};
$('cancel').onclick=async()=>{if(job){await api('/api/jobs/'+job,'DELETE');toast('Đã yêu cầu hủy sau đoạn hiện tại.')}};
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'&&!$('studio').hidden&&!$('guide').open){e.preventDefault();$('generate').click()}});
async function init(){
 config=await api('/api/config');voice=config.voices[0];$('text').value=config.sample;
 const specs=[['Phiên bản','Coco Studio 1.1.0'],['ONNX Runtime',config.ort+' · CPU'],['Số luồng CPU',config.threads],['Dung lượng Coco v1 ONNX',format(Math.round(config.size/1e5)/10)+' MB'],['Dung lượng VieNeu',format(Math.round(config.turbo_size/1e5)/10)+' MB'],['Ổ đĩa trống',format(Math.round(config.free/1e8)/10)+' GB'],['Tệp BERT','onnx/bambu_bert.onnx'],['Tệp tổng hợp','onnx/bambu_synth.onnx'],['Đầu ra','WAV · PCM 16-bit · Mono · 24 kHz']];
 $('specs').innerHTML=specs.map(([a,b])=>'<div class="row"><span>'+a+'</span><strong>'+b+'</strong></div>').join('');
 controls();count();voiceCards();loadTrack({sample:true,voice:voice.id});await refresh();
 job=sessionStorage.getItem('job');if(job){busy(true);poll().catch(failed)}
}
init().catch(failed);
