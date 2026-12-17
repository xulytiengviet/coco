'use strict';
const $=id=>document.getElementById(id);
const icon=name=>'<svg aria-hidden="true" class="icon" viewBox="0 0 24 24">'+icons[name]+'</svg>';
document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon));
const audio=$('audio'), play=$('play'), seek=$('seek');
let current='vi_nu2_bac', voices=[];
const original=$('quote').textContent;
const family=v=>v.id.startsWith('vt_')?'vt':'coco';
function portrait(v){
 const node=document.createElement(family(v)==='vt'?'span':'img');
 if(family(v)==='vt'){
  node.textContent=v.name.split(' ').map(word=>word[0]).slice(-2).join('');
  node.className='avatar '+v.gender;
  node.setAttribute('aria-hidden','true');
 }else{
  node.alt='';node.src='studio/web/faces/'+v.id+'.svg';
 }
 return node;
}
function renderWaves(){
 const lines=[];
 for(let i=0;i<48;i++){
  const u=i/47, paths=[];
  for(let x=0;x<=500;x+=2){
   const a=x/500;
   const y=88+Math.sin(a*13+u*2.9-1.1)*Math.sin(a*3.14)*54+
    Math.cos(a*21-u*3+1.7)*(17+u*5)+Math.sin(a*7+u*2)*9;
   paths.push((x?'L':'M')+x+' '+y.toFixed(1));
  }
  lines.push('<path d="'+paths.join(' ')+'" stroke="url(#colors)" fill="none" opacity="'+(.32+u*.58)+'" stroke-width=".82"/>');
 }
 $('waves').insertAdjacentHTML('beforeend',lines.join(''));
}
renderWaves();
const time=s=>String(Math.floor(s/60)).padStart(2,'0')+':'+String(Math.floor(s%60)).padStart(2,'0');
function progress(){
 const duration=audio.duration||0;
 $('now').textContent=time(audio.currentTime);
 $('end').textContent=time(Math.round(duration));
 seek.value=duration?audio.currentTime*100/duration:0;
}
function sync(){
 const state=!audio.paused;
 play.innerHTML=icon(state?'pause':'play');
 play.setAttribute('aria-label',state?'Tạm dừng':'Phát giọng mẫu');
 document.querySelectorAll('.voice').forEach(b=>{
  const selected=b.dataset.id===current;
  b.classList.toggle('chosen',selected);
  b.querySelector('.toggle').innerHTML=icon(state&&selected?'pause':'play');
  b.setAttribute('aria-label',(state&&selected?'Tạm dừng ':'Nghe thử ')+b.querySelector('strong').textContent);
 });
}
async function toggle(id){
 $('message').textContent='';
 if(id!==current){
  current=id;
  const v=voices.find(v=>v.id===id);
  const face=portrait(v);
  face.id='portrait';$('portrait').replaceWith(face);
  $('quote').textContent=family(v)==='vt'?'“Xin chào bạn, chúc bạn một ngày mới thật nhiều niềm vui.”':original;
  $('name').textContent=v.name;$('desc').textContent=v.label.replace(', miền',' · Miền');
  audio.src='studio/samples/'+id+'.wav?v=110';
  sync();
 }else if(!audio.paused){
  audio.pause();return;
 }
 try{await audio.play()}catch(e){if(e.name!=='AbortError')$('message').textContent='Không phát được giọng mẫu. Hãy thử tải lại trang.'}
}
function render(){
 const matches=voices.filter(v=>(!$('family').value||$('family').value===family(v))&&(!$('gender').value||$('gender').value===v.gender)&&(!$('region').value||$('region').value===v.region));
 $('message').textContent=matches.length?'':'Không có giọng phù hợp. Hãy đổi bộ lọc.';
 $('voices').replaceChildren(...matches.map(v=>{
  const b=document.createElement('button');
  b.className='voice';b.dataset.id=v.id;
  b.innerHTML='<span class="info"><strong></strong><small></small><em></em></span><span class="toggle"></span>';
  b.prepend(portrait(v));
  b.querySelector('strong').textContent=v.name;
  b.querySelector('em').textContent=family(v)==='vt'?'VieNeu Turbo':'Coco v1';
  b.querySelector('small').textContent=v.label.replace(', miền',' · Miền');
  b.onclick=()=>toggle(v.id);
  return b;
 }));
 sync();
}
audio.onloadedmetadata=audio.ontimeupdate=progress;
audio.onplay=audio.onpause=audio.onended=sync;
seek.oninput=()=>{if(audio.duration)audio.currentTime=audio.duration*seek.value/100};
play.onclick=()=>toggle(current);
$('family').onchange=$('gender').onchange=$('region').onchange=()=>{audio.pause();render()};
$('copy').onclick=async()=>{
 try{await navigator.clipboard.writeText($('example').textContent);$('copy').textContent='Đã sao chép'}
 catch{window.getSelection().selectAllChildren($('example'));$('copy').textContent='Nhấn Ctrl + C'}
 setTimeout(()=>$('copy').innerHTML='Sao chép '+icon('copy'),2200);
};
Promise.all(['voices','vieneu'].map(name=>fetch('studio/voices/'+name+'.json').then(r=>r.json()))).then(data=>{voices=data.flat();render()}).catch(()=>{
 $('message').textContent='Không tải được danh sách giọng đọc. Vui lòng tải lại trang.';
});
progress();
