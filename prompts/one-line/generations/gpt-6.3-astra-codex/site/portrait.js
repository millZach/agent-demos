const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const state = {
  mode:0, points:Line.original.slice(), layers:38, probe:0, shot:0,
  beat:-1, custom:false, playing:false, motion:!matchMedia('(prefers-reduced-motion:reduce)').matches
};
const vertical = matchMedia('(max-aspect-ratio:11/10),(max-width:720px)');
const modes=['art','code','math','story','music'];
const portrait=$('#portrait');
function time() {return state.motion ? performance.now()/1000 : 0;}
function updateArt(){Print.frame(state,time());}
let viewport;
function resize(){
  state.vertical=vertical.matches;
  viewport=portrait.getBoundingClientRect();
  Print.layout(state);
  if($('#drawDialog').open) paintPad();
}
function analyze() {
  state.measure=Line.stats(state.points);
  state.notes=Line.score(state.points);
  state.probe=48;
  state.shot=0;
}
function chapter(index,changeURL=true){
  stopSong();
  const old=state.mode;
  state.mode=(index+5)%5;
  const m=state.mode;
  if(changeURL) history.replaceState(null,'',location.href.split('#')[0]+(m?'#'+modes[m]:''));
  portrait.dataset.mode=m;
  $$('main section').forEach((section,i)=>section.hidden=i!==m);
  $$('nav button').forEach((button,i)=>i===m ? button.setAttribute('aria-current','page') : button.removeAttribute('aria-current'));
  $('#count').textContent='0'+(m+1);
  $('.track span').style.width=(m+1)*20+'%';
  $('#intro').textContent=state.custom ?
    'That ridge is yours. I can read the same line as a program, a graph, a story or a melody.' :
    'I’m Codex, an AI model. Draw a line and I’ll turn it into a landscape, code, math, a story and music.';
  $('.draw span').textContent=state.custom?'Draw again':'Draw your line';
  if(m===2) measure(state.probe);
  if(m===3) story();
  $('#layerCount').value=state.layers;
  resize();
  if(state.motion && (m!==old || state.custom)) {
    $('main').animate([{opacity:0,transform:'translateY(9px)'},{opacity:1,transform:'none'}],{duration:380,easing:'ease-out'});
    $('.scenery').animate([{opacity:.66},{opacity:1}],{duration:300,easing:'ease-out'});
  }
}
function measure(i) {
  state.probe=Number(i);
  $('#probe').value=i;
  const length=state.points.length-1;
  const pct=i/length*100, height=state.points[i]*100;
  $('#location').value=pct.toFixed(1)+'%';
  const label=state.measure.span<.00001?'Every point is at this height.' :
    (state.points[i]===state.measure.top?'This is the highest point.' :
      state.points[i]===state.measure.low?'This is the lowest point.' : 'Slide to explore the graph.');
  $('#mathText').textContent='I sampled 129 heights from 0 to 100. This one is '+height.toFixed(1)+'. '+label;
}
$('#probe').oninput=e=>{measure(e.target.value);updateArt()};
$('#plot').onpointerdown=e=>{
  e.currentTarget.setPointerCapture(e.pointerId);
  measure(Print.locate(e.clientX));updateArt();
};
$('#plot').onpointermove=e=>{
  if(e.currentTarget.hasPointerCapture(e.pointerId)){measure(Print.locate(e.clientX));updateArt();}
};
$('#peak').onclick=()=>{measure(state.measure.summit);updateArt()};
$('#layers').oninput=e=>{
  state.layers=Number(e.target.value);$('#layerCount').value=state.layers;updateArt();
};
function story(){
  const {summit,span,finish}=state.measure;
  const pair = span<.22 ? [
    'On the <i>level</i>',
    'On a road as flat as a windowsill, the postwoman saw a red house coming toward her. She put down her bag.',
    '“You’ve walked to me every day for thirty years,” said the house. “I thought it was my turn.”'
  ] : summit<43 ? [
    'The <i>descent</i>',
    'The peak came so early that Ada spent the rest of the day walking downhill, carrying a cup of tea for her father.',
    'At dusk he met her at the gate. The tea was cold. He held the cup in both hands to show her it was warm.'
  ] : finish<-.12 ? [
    'Down<i>hill</i>',
    'On the way down, Kit picked up every sound the valley had dropped. A bell. A whistle. A name spoken into the wind.',
    'She tipped the sounds out by the fire. The dog slept through the bell and the whistle. At the name he came running.'
  ] : summit>97 ? [
    'The last <i>step</i>',
    'The ridge kept rising. Just before the top, Ren stopped to let the shadow of a small bird go ahead.',
    'When he reached the summit the bird was waiting. For the rest of the walk, neither of them went first.'
  ] : [
    'A light <i>left on</i>',
    'Halfway up the second ridge, a girl paused to catch her breath. Below her, the little red house blinked twice.',
    'She blinked her torch twice in reply. In the kitchen, her father set a second bowl on the table.'
  ];
  state.storyLight=pair[0].startsWith('A light');
  $('#storyTitle').innerHTML=pair[0]+'<em>.</em>';
  $('#prose').textContent=pair[1+state.shot];
  $('#turn span').textContent=state.shot?'Read again':'Next page';
  $('#turn svg').style.transform=state.shot?'rotate(180deg)':'';
}
$('#turn').onclick=()=>{
  state.shot=1-state.shot;story();resize();
  if(state.motion)$('#prose').animate([{opacity:0},{opacity:1}],{duration:450});
};
$$('nav button').forEach((b,i)=>b.onclick=()=>chapter(i));
$$('.step button').forEach((b,i)=>b.onclick=()=>chapter(state.mode+(i?1:-1)));
$('#home').onclick=()=>chapter(0);
window.addEventListener('hashchange',()=>chapter(Math.max(0,modes.indexOf(location.hash.slice(1))),false));
document.addEventListener('keydown',e=>{
  if($('dialog[open]') || e.target.matches('input,textarea,[contenteditable]') || e.altKey || e.metaKey || e.ctrlKey)return;
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
    e.preventDefault();
    chapter(state.mode+(e.key==='ArrowRight'?1:-1));
    if(e.target.closest('nav'))$('nav [aria-current]').focus();
  }
});
function openDialog(id){
  stopSong();
  $(id).showModal();
}
for(const dialog of $$('dialog')){
  dialog.querySelector('.close').onclick=()=>dialog.close();
  dialog.addEventListener('click',e=>{
    if(e.target!==dialog)return;
    const r=dialog.getBoundingClientRect();
    if(e.clientX<r.x||e.clientX>r.right||e.clientY<r.y||e.clientY>r.bottom)dialog.close();
  });
}
function motionLabel(){$('#motion').textContent=state.motion?'Pause motion':'Enable motion';}
$('#motion').onclick=()=>{state.motion=!state.motion;motionLabel();updateArt()};
$('#about').onclick=()=>{motionLabel();openDialog('#aboutDialog')};
$('#watch').onclick=()=>{
  openDialog('#movie');
  const v=$('video');
  if(!v.getAttribute('src')) v.src=$('#downloadFilm').href;
  v.currentTime=0;v.play().catch(()=>{});
};
$('#movie').onclose=()=>$('video').pause();

// The source copy includes everything needed to draw this particular line offline.
let objectURL,markup;
$('#source').onclick=()=>{
  const fn=Line.contours.toString();
  $('#snippet').textContent=fn;
  const args=JSON.stringify(state.points);
  markup='<!doctype html><html lang="en"><meta charset="utf-8"><title>My contour drawing</title>'+
    '<body style="background:#f9f6ed;margin:0"><canvas style="width:100%;height:auto" width="1200" height="800"></canvas>'+
    '<script>\n'+fn+'\nconst heights = '+args+';\n'+
    'contours(document.querySelector("canvas").getContext("2d"), heights, '+state.layers+', 60, 60, 1080, 680);\n<\/script></body></html>';
  if(objectURL)URL.revokeObjectURL(objectURL);
  objectURL=URL.createObjectURL(new Blob([markup],{type:'text/html'}));
  $('#save').href=objectURL;
  $('#copied').textContent='';
  openDialog('#codeDialog');
};
$('#clipboard').onclick=async()=>{
  try {await navigator.clipboard.writeText(markup);$('#copied').textContent='Copied the complete HTML.';}
  catch {$('#copied').textContent='Clipboard unavailable. Use Save HTML to keep a copy.';}
};


// A pointer stroke replaces only the portion it crosses. A second stroke can edit the first.
const pad=$('#paper');
let working, anchor, cursor, pristine;
function paintPad() {
  const ctx=pad.getContext('2d');
  const w=pad.clientWidth,h=pad.clientHeight,scale=Math.min(devicePixelRatio || 1,2);
  pad.width=w*scale;pad.height=h*scale;
  ctx.scale(scale,scale);
  const x=i=>i/(Line.count-1)*(w-24)+12, y=v=>12+(1-v)*(h-24);
  ctx.fillStyle='#17423845';
  for(let i=0;i<=32;i++)for(let j=0;j<=14;j++)ctx.fillRect(x(i*4),y(j/14),1.25,1.25);
  ctx.beginPath();working.forEach((v,i)=>ctx.lineTo(x(i),y(v)));
  ctx.strokeStyle=pristine?'#486258a9':'#dc4721';ctx.lineWidth=3;
  ctx.lineJoin='round';ctx.lineCap='round';ctx.stroke();
  if(cursor!=null){
    ctx.beginPath();ctx.arc(x(cursor),y(working[cursor]),6,0,Math.PI*2);
    ctx.fillStyle='#15342c';ctx.fill();
  }
}
$$('.draw').forEach(b=>b.onclick=()=>{
  working=state.points.slice();anchor=null;cursor=null;pristine=true;openDialog('#drawDialog');paintPad();
});
function stroke(e) {
  const box=pad.getBoundingClientRect();
  const x=Math.round(Line.clamp((e.clientX-box.left-12)/(box.width-24))*(Line.count-1));
  const y=Line.clamp(1-(e.clientY-box.top-12)/(box.height-24));
  if(anchor===null)anchor=x;
  if(pristine && cursor===null)working.fill(y);
  for(let i=Math.min(x,anchor);i<=Math.max(x,anchor);i++)
    working[i]=anchor===x?y:Line.mix(working[anchor],y,(i-anchor)/(x-anchor));
  if(pristine){if(x>anchor)working.fill(y,x);if(x<anchor)working.fill(y,0,x);}
  cursor=anchor=x;paintPad();
}
pad.onpointerdown=e=>{pad.setPointerCapture(e.pointerId);anchor=null;stroke(e)};
pad.onpointermove=e=>{if(pad.hasPointerCapture(e.pointerId))stroke(e)};
pad.onlostpointercapture=()=>{anchor=null;cursor=null;pristine=false;paintPad()};
pad.onkeydown=e=>{
  if(!e.key.startsWith('Arrow'))return;
  e.preventDefault();pristine=false;cursor??=64;
  if(e.key==='ArrowLeft' || e.key==='ArrowRight'){
    cursor=Math.min(128,Math.max(0,cursor+(e.key==='ArrowLeft'?-4:4)));
  }else{
    working=working.map((v,i)=>Line.clamp(v+Math.exp(-((i-cursor)**2)/80)*(e.key==='ArrowUp'?.08:-.08)));
  }
  paintPad();
};
$('#surprise').onclick=()=>{working=Line.random();pristine=false;cursor=null;paintPad()};
$('#reset').onclick=()=>{working=Line.original.slice();pristine=true;cursor=null;paintPad()};
$('#apply').onclick=()=>{
  state.custom=working.some((v,i)=>v!==Line.original[i]);
  state.points=working.slice();analyze();
  $('#drawDialog').close();chapter(state.mode);
};

// Web Audio synthesizes short felt-piano tones. Schedule against the audio clock.
let audio,bus,started,paused=0;
const period=.46;
function tone(at,hz,vol,decay,pan){
  const p=audio.createStereoPanner();
  p.pan.value=pan;p.connect(bus);
  for(const [over,weight] of [[1,1],[2.002,.28],[3.006,.09],[4.013,.045]]){
    const osc=audio.createOscillator(),g=audio.createGain();
    osc.frequency.value=hz*over;
    g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(vol*weight,at+.009);
    g.gain.exponentialRampToValueAtTime(.00003,at+decay/Math.sqrt(over));
    osc.connect(g).connect(p);osc.start(at);osc.stop(at+decay+.1);
  }
}
function songLabel(label) {
  $('#listen span').textContent=label;
  $('#listen use').setAttribute('href',state.playing?'#pause':'#play');
}
function stopSong(hold=false) {
  if(state.playing && hold) paused=Math.max(0,Math.floor((audio.currentTime-started)/period));
  if(!hold || paused>=16)paused=0;
  state.playing=false;state.beat=hold?paused:-1;
  if(bus){
    const old=bus;bus=null;
    old.gain.setTargetAtTime(0,audio.currentTime,.013);
    setTimeout(()=>old.disconnect(),100);
  }
  songLabel(hold?'Resume':'Play melody');
  if(state.mode===4)updateArt();
}
$('#listen').onclick=async()=>{
  if(state.playing){stopSong(true);return;}
  try {
    audio??=new AudioContext();
    await audio.resume();
    if(state.mode!==4 || $('dialog[open]'))return;
    bus=audio.createGain();bus.gain.value=.76;bus.connect(audio.destination);
    started=audio.currentTime+.035-paused*period;
    state.playing=true;songLabel('Pause');
    state.notes.forEach(({hz},i)=>{
      if(i<paused)return;
      const at=started+i*period;
      tone(at,hz,.205,2.3,(i/15-.5)*.8);
      if(i%4===0)tone(at,[73.416,87.307,65.406,73.416][i/4],.155,3.5,0);
      tone(at+.19,hz,.035,1.6,.32);
    });
    $('#audioStatus').textContent='';
  }catch{stopSong();$('#audioStatus').textContent='Sound is unavailable in this browser. Try enabling audio.'}
};
let lastFrame=0;
function tick(now){
  if(state.playing){
    state.beat=Math.max(0,(audio.currentTime-started)/period);
    if(state.beat>17.75){stopSong();songLabel('Replay');}
  }
  if(now-lastFrame>30 && (state.playing || state.motion) && (state.mode===0 || state.mode>=3) && !$('dialog[open]')){
    updateArt();lastFrame=now;
  }
  requestAnimationFrame(tick);
}
analyze();chapter(Math.max(0,modes.indexOf(location.hash.slice(1))),false);
document.fonts.ready.then(updateArt);
let queued;
const observer=new ResizeObserver(([entry])=>{
  const {width,height}=entry.contentRect;
  if(width===viewport.width && height===viewport.height && vertical.matches===state.vertical)return;
  cancelAnimationFrame(queued);queued=requestAnimationFrame(resize);
});
observer.observe(portrait);
requestAnimationFrame(tick);
