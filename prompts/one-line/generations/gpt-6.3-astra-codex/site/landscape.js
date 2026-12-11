// A woodblock print made entirely with paths. Cache the ink, animate only birds, smoke and music.
const Print = (() => {
  const {sin, cos, PI, floor, sqrt, abs, min, max} = Math;
  const {mix, sample, clamp} = Line;
  const TAU = 2 * PI;
  const base = document.querySelector('#ink'), live = document.querySelector('#air');
  const c = base.getContext('2d', {alpha:false,willReadFrequently:true}), a = live.getContext('2d');
  let W,H,U,dpr,portrait,mode,points,seed,scene,perch,disk,shot;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  const table = new Float32Array(8192);
  seed = 7523;
  for (let i=0; i<table.length; i++) table[i] = random() * 2 - 1;
  function noise(t) {
    const i=floor(t), f=t-i;
    return mix(table[i&8191], table[(i+1)&8191], f*f*(3-2*f));
  }
  function crags(t) {
    return noise(t*13)*.43 + noise(t*32)*.24 + noise(t*71)*.15 + noise(t*142)*.088
         + noise(t*338)*.058 + noise(t*737)*.038 + noise(t*1597)*.021;
  }
  function ramp(top,bottom,colors) {
    const grad=c.createLinearGradient(0,H*top,0,H*bottom);
    colors.forEach((color,i)=>grad.addColorStop(i/(colors.length-1),color));
    return grad;
  }
  function circle(ctx,x,y,r,fill) {
    ctx.beginPath(); ctx.arc(x,y,r,0,TAU); ctx.fillStyle=fill; ctx.fill();
  }
  function polygon(arr,fill) {
    c.fillStyle=fill; c.beginPath();
    for(const p of arr) c.lineTo(...p);
    c.closePath(); c.fill();
  }
  function sky() {
    const dark = mode >= 3;
    const light = ['#f9f6ec','#faf5e9','#fae3c7','#fad0ac'];
    const dusk = ['#15252f','#34475c','#a4695a','#ffb661'];
    const night = ['#071929','#102a3d','#284862','#cea484'];
    const ground = dark ? (mode===4 || shot ? night : dusk) : light;
    const horizon=portrait?.82:.66;
    c.fillStyle = ramp(portrait?.26:.04,horizon,ground);
    c.fillRect(0,0,W,H);
    if(!dark || !portrait) {
      const g=c.createLinearGradient(.24*W,0,.74*W,0);
      g.addColorStop(0,dark?'#132531bc':'#f9f6ed');g.addColorStop(1,dark?'#13253100':'#f9f6ed00');
      c.fillStyle=g;c.fillRect(0,0,W,H);
    }
    if(dark) {
      for(let i=0;i<330;i++) {
        const x=random()*W, y=random()*H*horizon;
        c.globalAlpha=(.15+.85*random())*(1-y/H)*clamp(x/W*2-.34);
        circle(c,x,y,(.25+random()**4*1.3)*U,'#fff4cf');
      }
      c.globalAlpha=1;
    }
    const size=(portrait ? min(W*.176,H*.094) : min(.142*W,.228*H));
    const r=dark ? size*(mode===3?.47:.29) : size;
    const x=W*.735, y=H*(portrait?(dark?.566:.606):(dark?.27:.37));
    disk={x,y,r};
    if(mode===2)return;
    if(mode!==4) {
      c.save();
      if(dark) {
        const halo=c.createRadialGradient(x,y,r,x,y,4*r);
        halo.addColorStop(0,'#ffeeaa2b');halo.addColorStop(1,'#ffe4ac00');
        circle(c,x,y,4*r,halo);
      }
      circle(c,x,y,r,dark?'#fff1c1':ramp((y-r)/H,(y+r)/H,['#f54722','#ff5f29','#fb8c4c']));
      c.clip();
      // Horizontal ink breaks in the lower half of the sun.
      for(let i=0;i<60;i++) {
        c.fillStyle='#ffefcb';c.globalAlpha=random()*.27;
        c.fillRect(x-r+random()*r*1.8,y+r*random(),r*random()*.65,random()*1.8*U);
      }
      c.restore();
    }
    if(mode===0 || mode===3) {
      for(let i=0;i<17;i++){
        const xx=W*(.405+random()*.66), yy=y+r*(random()*1.54-.38);
        const radius=U*(38+random()*115);
        c.fillStyle=dark?'#ffd69f':'#fff9e7';
        for(let n=0;n<19;n++){
          c.globalAlpha=.02+random()*.094;
          const d=random()*2-1;
          c.fillRect(xx+radius*d,yy+(d*3+random()*8)*U,radius*(1-abs(d))*random(),U*(.25+random()*1.6));
        }
      }
      c.globalAlpha=1;
    }
  }
  function ridge(x,i) {
    const t=portrait ? x*1.04-.01 : (x-.385)/.648;
    const artH = portrait ? .465 : 1, artY = portrait ? .437 : 0;
    const lift = p => (artY + artH*p) * H;
    const profile = sample(points,t)*(portrait?1:clamp((x-.345)/.09));
    const off = max(0, .425-x);
    const bank = portrait ? 0 : .51*off + .13*Math.exp(-((x-.305)**2)/.032);
    const f=crags(x+91.3*i);
    if (i===0 || i===1) {
      return lift(.635-.41*profile+(.032+.042*i)+.035*sin(x*17+i*5)+f*.056 + bank);
    }
    if(i===2) return lift(.664-.405*profile+f*.036+bank);
    if(i===3) return lift(.752-.342*profile+.08*sin(9*x-2.78)+f*.082+bank*.68);
    if(i===4) return lift(.729-.17*profile+.111*sin(10*x+1.4)+f*.07+bank*.83);
    if(i===5) return lift(.868-.33*x+.09*cos(x*10-5.85)+f*.053+(portrait?0:.034+.065*clamp((.47-x)*6)));
    if(i===6) return lift(.89-.23*x+.039*sin(x*12+.6)+f*.036);
    if(i===7) return lift(.90-.059*x+.052*sin(x*8-2.4)+f*.043);
    return lift(.944-.032*x+.018*sin(x*11+1.43)+f*.021);
  }
  function fir(x,y,h,color) {
    const b=h*(.17+random()*.139);
    const tilt=(random()-.5)*h*.092;
    c.fillStyle=color;
    c.beginPath(); c.moveTo(x+tilt,y-h);
    const n = min(32,4+floor(h/(3*U)));
    for(const side of [-1,1]) {
      for(let j=1; j<n; j++){
        const t=side<0?j/n:1-j/n;
        const xx=x+tilt*(1-t), yy=y+(t-1)*h;
        const dx=side*b*(.09+.91*t)*(.53+random()*.53);
        if(side<0)c.lineTo(xx+dx*.34,yy-.027*h);
        c.lineTo(xx+dx,yy+h*(.035+random()*.04));
        if(side>0)c.lineTo(xx+dx*.34,yy-.027*h);
      }
      if(side<0)c.lineTo(x,y+.04*h);
    }
    c.fill();
    if(h>10*U)c.fillRect(x-h*.01,y-h*.26,h*.021,h*.37);
  }
  function mountains() {
    const day=[
      ['#efceb0','#f8d9bc'],['#deb495','#f9dbc1'],['#c37b59','#f0c6a4'],
      ['#965949','#e7b492'],['#77524a','#dd9b73'],['#3a4b4a','#a4846d'],
      ['#203938','#5a6054'],['#162c2a','#2a3c35'],['#101f20','#101f20']];
    const dusk=[
      ['#948188','#c9a392'],['#85676d','#d59375'],['#6a535b','#b97665'],
      ['#473e4d','#946559'],['#332f3e','#75565d'],['#222535','#4b4050'],
      ['#1b1f2a','#373240'],['#151924','#24283a'],['#101622','#101622']];
    const night=[
      ['#506378','#7590a1'],['#455c74','#62798a'],['#344d64','#587791'],
      ['#2b4256','#48617a'],['#1e364a','#385368'],['#132c3d','#274259'],
      ['#0e2334','#192f41'],['#0b1c2b','#162739'],['#071622','#071622']];
    const palette= mode===0 ? day : (shot || mode===4 ? night : dusk);
    const N=Math.ceil(W/min(U*.79,1)), dx=W/N;
    for(let i=0; i<9; i++) {
      const [edge,fog]=palette[i];
      const cabinScale=min(U*(mode===3?1.7:1.12),W*.0021);
      const ledge=ridge(.813,6);
      const top=Array.from({length:N+1},(_,j)=>{
        const t=j/N;
        if(i!==6)return ridge(t,i);
        const d=abs(t-.813)*W/cabinScale;
        return mix(ledge,ridge(t,i),clamp((d-24)/30));
      });
      const avg=top.reduce((s,y)=>s+y,0)/top.length;
      const low=min(...top);
      c.save();
      c.beginPath();c.moveTo(-1,H+2);
      for(let j=0;j<=N;j++) c.lineTo(j*dx,top[j]);
      c.lineTo(W+1,H+2);c.closePath();
      c.fillStyle=ramp(low/H, max(avg/H+.12, low/H+.16),[edge,fog]);c.fill();
      // Sloping cuts. Curved bands follow the peaks like grain in a block of wood.
      if(i<8){
        c.strokeStyle= i<5?'#fff1cb':'#ffd5af';
        for(let k=0;k<63;k++){
          const z=k/63;
          c.beginPath();
          c.globalAlpha = (i===2?.52:i<5?.32:.16)*(.23+.77*random())*(1-z);
          c.lineWidth=U*(.5+random()*.73);
          for(let j=0;j<=N;j+=6){
            const u=j/N;
            const w=.24+.11*sin(u*13+i*3+z)+.059*cos(u*37+z)+.01*noise(57*u+k);
            const id=min(N,max(0,j+floor(z*.067*N*sin(u*11+i))));
            const h=mix(top[id],avg,z*.36);
            c.lineTo(j*dx,max(top[j]+U,h+H*(.001+z*w)*(portrait?.46:1)));
          }c.stroke();
        }
        c.globalAlpha=1;
        // Speckled shadow on the lee side of each crest.
        c.fillStyle='#1c2323';
        for(let j=0;j<N;j+=2) {
          const slope=(top[min(j+13,N)]-top[max(j-13,0)])/(dx*26);
          if(slope<.06)continue;
          c.globalAlpha=min(.26,slope*.19);
          for(let k=0;k<6;k++) {
            c.fillRect(j*dx+random()*dx*3,top[j]+random()**2*U*92,random()*1.7*U,U*random()*1.6);
          }
        }
      }
      c.restore();
      if(i>=4) {
        const treeSize=[0,0,0,0,8,18,30,63,96][i]*U;
        const density=W/(treeSize*.1);
        for(let j=0;j<density;j++){
          const t=random(), x=t*W;
          if(i===6 && abs(t-.813)<.05)continue;
          const h=treeSize*(.21+.79*random()**2)*(.73+.27*noise(t*36+90*i))*(.7+.3*sin(t*50+i));
          if(h<U*1.45)continue;
          fir(x,sample(top,t)+h*.17,h,edge);
        }
      }
      if(i===6) {
        const t=.813;
        cabin(W*t,ledge,cabinScale);
        for(const [q,f] of [[-.065,48],[-.052,71],[.042,45],[.057,70],[.074,82],[.09,58]]) {
          const xt=t+q*(portrait?1.69:1);
          fir(W*xt,sample(top,xt)+4*U,f*U*(mode===3?1.15:1),edge);
        }
      }
    }
    // The foreground is continuous with the navigation.
    c.fillStyle=ramp(.82,1,[palette[8][1]+'00',palette[8][1],palette[8][1]]);
    c.fillRect(0,.82*H,W,H*.18);
  }
  function cabin(x,y,z) {
    c.save(); c.translate(x,y+z);c.scale(z,z);
    polygon([[-22,-14],[-12,-24],[0,-13],[0,1],[-22,1]],'#f9d5a2');
    c.fillStyle='#cf4021';c.fillRect(-1,-14,23,15);
    c.fillStyle='#273331';c.fillRect(11,-26,4,9);
    polygon([[-12,-25],[11,-25],[25,-13],[0,-13]],'#ff6331');
    polygon([[-26,-13],[-12,-26],[2,-13],[-1,-13],[-12,-22],[-23,-13]],'#2b2926');
    c.fillStyle='#352724';c.fillRect(-16,-9,6,10);
    c.fillStyle='#ffe287';
    if(mode>=3) {c.shadowColor='#ff773b';c.shadowBlur=9*z;}
    c.fillRect(4,-10,4,6);c.fillRect(13,-10,4,6);c.fillRect(-15,-8,4,4);
    c.restore();
    perch={x:x+13*z,y:y-25*z,z};
  }
  function texture() {
    const image=c.getImageData(0,0,base.width,base.height), p=image.data;
    for(let j=0;j<p.length;j+=4){
      const n=(random()+random()-.999)*(p[j]>218?10:15);
      p[j]+=n; p[j+1]+=n; p[j+2]+=n;
    }
    c.putImageData(image,0,0);
  }
  function etching() {
    const left=portrait?(mode===2?.108:.06):.434, size=portrait?(mode===2?.82:.875):.529;
    const start=portrait?(mode===2?.536:.505):.222, height=portrait?.281:.559;
    scene={x:left*W,y:start*H,w:size*W,h:height*H};
    const {x,y,w,h}=scene;
    if(mode===1) {
      const {x:sx, y:sy, r}=disk;
      c.fillStyle='#fbf3de';
      for(let i=1;i<26;i++){
        const t=i/26, b=Math.sqrt(1-t*t)*r;
        c.globalAlpha=t*.91;c.fillRect(sx-b,sy+t*r,b*2,U*(1+4*t));
      }
      c.globalAlpha=1;
    }
    if(mode===2) {
      c.fillStyle='#38514d53';
      for(let i=0;i<=32;i++) for(let j=0;j<=20;j++)
        circle(c,x+w*i/32,y+h*j/20,1.15*U,c.fillStyle);
    }
  }
  function layout(state) {
    const box=base.getBoundingClientRect();
    W=box.width;H=box.height;portrait=state.vertical;
    U=portrait?min(W/524,H/834):min(W/1380,H/813);
    dpr=min(window.devicePixelRatio||1,2,2900/W);
    for(const cv of [base,live]) {cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr)}
    for(const ctx of [c,a]) ctx.setTransform(base.width/W,0,0,base.height/H,0,0);
    mode=state.mode;points=state.points;shot=state.shot;seed=12587;
    perch=null;
    sky();
    if(mode===1 || mode===2) etching();
    else mountains();
    texture();
    frame(state,0);
  }
  function birds(t) {
    a.fillStyle=mode===0?'#1b2825':'#f5dbb5';
    const groupX=portrait?.335:.535, groupY=portrait?.563:.244;
    const v=U*(portrait?.74:1);
    for(const [dx,dy,s,phase] of [[-61,28,7,2],[-41,-7,8,3],[-2,13,12,1],[52,-10,10,5],[91,-22,7,4],[74,15,5,2],[30,26,6,1]]) {
      const x=W*groupX+(dx+39*sin(t*.13+1)-22+3*cos(t*.31+phase))*v;
      const y=H*groupY+(dy+7*sin(t*.38+phase*.37))*v;
      const b=sin(t*3.3+phase)*.21-.38;
      a.save();a.translate(x,y);a.scale(v*s,v*s);
      a.rotate(.22*sin(phase+t*.44));a.beginPath();
      a.moveTo(-1,b);a.quadraticCurveTo(-.42,b-.16,0,-.075);
      a.quadraticCurveTo(.34,b-.32,1,b-.12);
      a.quadraticCurveTo(.45,b-.037,0,.123);
      a.quadraticCurveTo(-.6,b+.042,-1,b);a.fill();a.restore();
    }
  }
  function smoke(t) {
    const {x,y,z}=perch;
    a.save(); a.translate(x,y);a.scale(z,z);
    for(let j=0;j<3;j++) {
      a.strokeStyle='#fff8d9';a.lineWidth=1.35+j*.33;a.beginPath();
      for(let i=0;i<32;i++) {
        a.globalAlpha=(.36-j*.09)*(1-i/32);
        const u=i/32, px=u*(12*sin(u*7-t*1.3+j*.37)-25), py=-i*1.55;
        a.lineTo(px,py);a.stroke();a.beginPath();a.moveTo(px,py);
      }
    }
    a.restore();
  }
  function frame(state,t) {
    a.clearRect(0,0,W,H);
    if(mode===0 || mode===3) {birds(t);smoke(t);}
    if(mode===3 && state.storyLight){
      const u=t%5;
      const intensity=Math.exp(-((u-.8)**2)*65)+Math.exp(-((u-1.35)**2)*65);
      const {x,y,z}=perch;
      a.save();a.globalAlpha=intensity;
      const X=shot?W*.58:x-2*z,Y=shot?ridge(.58,3)+4*U:y+18*z;
      const halo=a.createRadialGradient(X,Y,0,X,Y,35*z);
      halo.addColorStop(0,'#fff9dd');halo.addColorStop(.23,'#ffcc68b0');halo.addColorStop(1,'#f7762300');
      circle(a,X,Y,35*z,halo);a.restore();
    }
    if(mode===1) Line.contours(a,points,state.layers,scene.x,scene.y,scene.w,scene.h);
    if(mode===2) graph(state);
    if(mode===4) music(state,t);
  }
  function graph(state) {
    const {x,y,w,h}=scene, n=points.length-1;
    const px=i=>x+w*i/n, py=v=>y+h*(1-v), i=state.probe, q=px(i), v=py(points[i]);
    const unit=max(.78,U);
    a.save();a.strokeStyle='#526259';a.lineWidth=1;
    a.beginPath();a.moveTo(x,y-7);a.lineTo(x,y+h);a.lineTo(x+w+7,y+h);a.stroke();
    a.font='500 '+13*unit+'px "DM Sans", sans-serif';a.fillStyle='#43554e';a.textAlign='center';
    for(let k=0;k<=4;k++) {
      a.fillText(k*25+'%',x+k*w/4,y+h+21*unit);
      if(k) {a.textAlign='right';a.fillText(k*25,x-10*unit,y+(1-k/4)*h+4*unit);a.textAlign='center'}
    }
    a.beginPath();
    points.forEach((p,j)=>a.lineTo(px(j),py(p)));
    a.strokeStyle='#143d38';a.lineWidth=3*unit;a.lineJoin='round';a.stroke();
    a.lineTo(x+w,y+h);a.lineTo(x,y+h);a.closePath();
    const fill=a.createLinearGradient(x,y,x,y+h);
    fill.addColorStop(0,'#19443c50');fill.addColorStop(1,'#19443c00');a.fillStyle=fill;a.fill();
    a.strokeStyle='#d94620';a.setLineDash([4,4]);a.lineWidth=1.6;a.beginPath();
    a.moveTo(x,v);a.lineTo(q,v);a.lineTo(q,y+h);a.stroke();a.setLineDash([]);
    circle(a,q,v,10*unit,'#fffaec');circle(a,q,v,6.5*unit,'#e64518');
    const label=(points[i]*100).toFixed(1);
    const cx=max(x+29*unit,min(q,x+w-29*unit)),cy=v-36*unit;
    a.fillStyle='#bf3716';a.beginPath();a.roundRect(cx-29*unit,cy-15*unit,58*unit,30*unit,15*unit);a.fill();
    a.fillStyle='#fffef7';a.font='600 '+14*unit+'px "DM Sans", sans-serif';a.fillText(label,cx,cy+5*unit);
    a.restore();
  }
  function music(state,t) {
    const left=portrait?.066:.448, right=portrait?.934:.954;
    const notes=state.notes, p=state.beat;
    const pos=i=>[W*mix(left,right,i/15),H*((portrait?.715:.495)-notes[i].v*(portrait?.215:.31))];
    a.save();a.beginPath();
    notes.forEach((v,i)=>a.lineTo(...pos(i)));
    a.strokeStyle='#fff2be80';a.lineWidth=1.1*U;a.stroke();
    for(let i=0;i<notes.length;i++){
      const [x,y]=pos(i);
      const pulse=p>=0?max(0,1-abs(i-p)):0;
      const bottom=H*(portrait?.789:.704);
      const g=a.createLinearGradient(0,y,0,bottom);
      g.addColorStop(0,'#fff5d9ce');g.addColorStop(1,'#fff5d909');
      a.strokeStyle=g;a.lineWidth=1.2*U;a.beginPath();a.moveTo(x,y);a.lineTo(x,bottom);a.stroke();
      const r=U*(5+5*pulse+sin(i*2+t*2));
      if(pulse>0)circle(a,x,y,30*pulse*U,'#ff90403f');
      a.shadowBlur=(9+pulse*24)*U;a.shadowColor=pulse>0?'#ff8432':'#fff4cb';
      circle(a,x,y,r,pulse>0?'#ffa34e':'#fff3c6');a.shadowBlur=0;
    }
    a.restore();
  }
  function locate(clientX) {
    return Math.round(Line.clamp((clientX-base.getBoundingClientRect().left-scene.x)/scene.w)*(points.length-1));
  }
  return {layout,frame,locate};
})();
