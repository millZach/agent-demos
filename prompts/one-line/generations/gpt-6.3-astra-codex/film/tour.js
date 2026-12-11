// Camera cues for a real-time recording of the page in Chrome.
(() => {
  const clamp=Line.clamp;
  function ease(a,b,t){
    const u=clamp((t-a)/(b-a));
    return u*u*(3-2*u);
  }
  const trace=Line.smooth(Line.fromKnots([
    [0,.16],[.041,.223],[.088,.43],[.122,.456],[.167,.33],[.20,.405],[.26,.743],
    [.30,.806],[.352,.64],[.386,.633],[.428,.47],[.477,.356],[.513,.422],
    [.57,.665],[.619,.73],[.675,.941],[.711,.916],[.743,.787],[.776,.755],
    [.854,.448],[.903,.376],[.96,.541],[1,.602]
  ]),4);
  window.cueNotes=Line.score(trace).map(n=>n.midi);
  const style=document.createElement('style');
  style.textContent='::view-transition-old(root),::view-transition-new(root){animation-duration:.38s;animation-timing-function:ease-in-out} #paper {cursor:none} #portrait {transform-origin:50% 50%}';
  document.head.append(style);
  function marker(el) {
    const pt=document.createElement('span');
    pt.style.cssText='position:fixed;display:block;width:25px;height:25px;margin:-12px;border-radius:50%;z-index:20;background:#fc5729;border:3px solid #fff8e8;box-shadow:0 1px 8px #5320004d;pointer-events:none;opacity:0';
    el.append(pt);return pt;
  }
  const dot=marker(document.body),nib=marker($('#drawDialog'));
  function move(pt,x,y,opacity,s=1){
    pt.style.left=x+'px';pt.style.top=y+'px';pt.style.opacity=opacity;
    pt.style.transform='scale('+s+')';
  }
  function point(el,t,a,b,x=.53){
    const rect=el.getBoundingClientRect();
    const frac=ease(a,a+.49,t),exit=ease(b,b+.2,t);
    const dx=x*rect.width, u=1-frac;
    move(dot,rect.left+dx+u*93,rect.top+rect.height*.67+u*60,
      ease(a,a+.16,t)-exit,1-.39*Math.sin(ease(b-.14,b+.09,t)*Math.PI));
  }
  const actions=[
    [2.21,()=>{$('#imageView .draw').click();working=[];paintPad()}],
    [4.8,()=>{working=trace.slice();cursor=null;pristine=false;$('#apply').click()}],
    [6.35,()=>{state.layers=3;$('#layers').value=3;chapter(1)}],
    [8.91,()=>{state.probe=0;chapter(2)}],
    [11.34,()=>chapter(3)],
    [13.98,()=>chapter(4)],
    [14.5,()=>{$('#listen span').textContent='Pause';$('#listen use').setAttribute('href','#pause')}],
    [18.49,()=>{state.points=Line.original.slice();state.custom=false;analyze();chapter(0)}]
  ];
  let evt=0;
  function frame(t){
    while(evt<actions.length && t>=actions[evt][0]){
      const action=actions[evt++][1];
      if(evt>=3 && evt!==7 && document.startViewTransition) document.startViewTransition(action);
      else action();
    }
    dot.style.opacity=0;
    if(t<2.21) {
      point($('#imageView .draw'),t,1.54,2.2,.83);
    }else if(t<4.8) {
      if(t<4.29){
        const u=ease(2.56,4.18,t);
        const i=Math.round(u*128);
        working=trace.slice(0,i+1);pristine=false;
        cursor=null;paintPad();
        const r=pad.getBoundingClientRect();
        move(nib,r.left+13+(r.width-26)*u,r.top+13+(1-Line.sample(trace,u))*(r.height-26),
          ease(2.36,2.56,t)-ease(4.13,4.27,t),.85);
      }else{
        const r=$('#apply').getBoundingClientRect();
        move(nib,r.right-32,r.bottom-14,ease(4.3,4.58,t),1-ease(4.65,4.79,t)*.43);
      }
    }
    if(t>5.7 && t<6.35)point($$('nav button')[1],t,5.72,6.35,.81);
    if(state.mode===1){
      $('#layers').value=Math.round(3+ease(6.69,8.39,t)*54);
      $('#layers').oninput({target:$('#layers')});
    }
    if(state.mode===2) {
      const i=Math.round(ease(9.18,10.77,t)*state.measure.summit);
      measure(i);updateArt();
    }
    if(state.mode===3) Print.frame(state,t-11.36);
    if(state.mode===4){
      state.beat=(t-14.5)*4;
      Print.frame(state,t);
    }
    if(state.mode===0)Print.frame(state,t%20);
  }
  // Keep the score locked to the recording even when Chrome coalesces two paints.
  state.motion=false;
  window.startTake=()=>{
    const start=performance.now();
    function play(now) {
      const t=Math.max(0,(now-start)/1000);
      frame(t);
      if(t<20.04)requestAnimationFrame(play);
    }
    requestAnimationFrame(play);
    return performance.timeOrigin+start;
  };
})();
