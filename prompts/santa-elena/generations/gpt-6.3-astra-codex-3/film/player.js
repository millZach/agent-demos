import {create} from './world.js'
const $=q=>document.querySelector(q)
const screen=$('#film'),canvas=$('canvas'),track=$('audio'),seek=$('#seek')
const duration=45,clock=()=>performance.now()/1000
const icons={
  play:'<path d="M6 4l13 8-13 8Z" fill="currentColor" stroke="none"/>',
  pause:'<path d="M8 5v14m8-14v14" stroke-width="3.25"/>',
  volume:'<path d="M3 9h4l5-5v16l-5-5H3Z"/>',
  on:'<path d="M16 9q3 3 0 6m3-9q6 6 0 12"/>',
  off:'<path d="M16 10l5 5m-5 0 5-5"/>'
}
const svg=path=>'<svg viewBox="0 0 24 24" aria-hidden="true">'+path+'</svg>'
let movie,position=0,playing=false,audible=false,since=0,request=0,hide=0,limit=1920
function textTime(n){return '0:'+String(Math.floor(n)).padStart(2,'0')}
function updateControls(){
  const p=$('#play'),s=$('#sound')
  p.innerHTML=svg(playing?icons.pause:icons.play)
  s.innerHTML=svg(icons.volume+(audible?icons.on:icons.off))+'<span>'+(audible?'Mute':'Sound on')+'</span>'
  p.title=playing?'Pause':'Play';p.setAttribute('aria-label',p.title)
  s.title=(audible?'Mute':'Turn on sound')+' (M)';s.setAttribute('aria-label',s.title)
}
function show(){
  clearTimeout(hide);screen.classList.remove('idle')
  if(playing)hide=setTimeout(()=>screen.classList.add('idle'),audible?2100:3500)
}
function draw(t){
  position=Math.min(duration,Math.max(0,t));movie.draw(position)
  seek.value=position;seek.style.setProperty('--at',position/duration*100+'%')
  $('#elapsed').textContent=textTime(position)
}
function tick(){
  if(!playing)return
  const t=audible&&(track.ended||!track.paused)?track.currentTime:clock()-since
  draw(t)
  if(position>=duration-.008||(audible&&track.ended)){draw(duration);pause();return}
  request=requestAnimationFrame(tick)
}
function pause(){
  cancelAnimationFrame(request);playing=false;track.pause();updateControls();show()
}
function sync(){
  since=clock()-position
  if(!audible||!playing){track.pause();return}
  track.currentTime=position
  track.play().catch(e=>{
    if(e.name==='AbortError')return
    audible=false;since=clock()-position;updateControls()
    console.warn('Audio could not start',e)
  })
}
function play(){
  if(playing)return
  if(position>=duration-.01)position=0
  playing=true;sync();show();updateControls();tick()
}
function jump(t){draw(t);sync();show()}
function resize(){
  const w=Math.max(384,Math.min(limit,Math.round(canvas.clientWidth*devicePixelRatio/16)*16))
  movie.resize(w,w*9/16,4);draw(position)
}
function sound(){
  audible=!audible;sync();updateControls();show()
}
function fullscreen(){
  if(document.fullscreenElement)document.exitFullscreen()
  else if(document.fullscreenEnabled)document.documentElement.requestFullscreen().catch(console.warn)
}
function bind(){
  $('#play').onclick=()=>playing?pause():play()
  $('#sound').onclick=sound
  $('#restart').onclick=()=>{jump(0);play()}
  $('#wide').onclick=fullscreen
  if(!document.fullscreenEnabled)$('#wide').hidden=true
  document.addEventListener('fullscreenchange',()=>{
    let label=document.fullscreenElement?'Exit fullscreen':'Fullscreen'
    $('#wide').setAttribute('aria-label',label);$('#wide').title=label+' (F)'
  })
  seek.oninput=()=>jump(+seek.value)
  canvas.onclick=()=>{if(screen.classList.contains('idle'))show();else if(playing)pause();else play()}
  screen.onpointermove=show;screen.onfocusin=show
  document.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return
    if(e.target.tagName==='BUTTON'&&e.code==='Enter')return
    switch(e.code){
      case 'Space':case 'KeyK':playing?pause():play();break
      case 'ArrowRight':jump(position+3);break
      case 'ArrowLeft':jump(position-3);break
      case 'KeyR':jump(0);play();break
      case 'KeyM':sound();break
      case 'KeyF':fullscreen();break
      default:return
    }
    e.preventDefault()
  })
  let wait
  addEventListener('resize',()=>{clearTimeout(wait);wait=setTimeout(resize,125)})
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing)pause()})
}
async function start(){
  const music=fetch(new URL('./score.mp3',import.meta.url)).then(r=>{
    if(!r.ok)throw new Error('Soundtrack unavailable')
    return r.blob()
  }).then(blob=>{track.src=URL.createObjectURL(blob)}).catch(e=>{
    $('#sound').hidden=true;console.warn(e)
  })
  movie=await create(canvas)
  const params=new URLSearchParams(location.search)
  if(params.has('capture')){
    const w=Math.min(3840,Math.max(384,Number(params.get('capture'))||1920))
    movie.resize(w,Math.round(w*9/16),4)
    window.drawFilmFrame=draw;draw(0)
    canvas.style.opacity=1;$('#notice').hidden=true;$('#notice').style.display='none'
    return
  }
  if(matchMedia('(pointer:coarse)').matches)limit=1280
  // Warm both shader sets before the cut under the surface.
  movie.resize(384,216,4);movie.draw(39.85);movie.draw(22);movie.draw(19.77);movie.draw(8.2);movie.draw(2.35);resize()
  await music
  bind();updateControls();screen.classList.add('ready')
  if(!matchMedia('(prefers-reduced-motion:reduce)').matches&&!document.hidden)play()
}
function failed(e){
  pause();screen.classList.remove('ready')
  $('#message').textContent='The film needs WebGL 2 and hardware acceleration. Reload after checking your browser settings.'
  console.error(e)
}
canvas.addEventListener('webglcontextlost',failed)
start().catch(failed)
