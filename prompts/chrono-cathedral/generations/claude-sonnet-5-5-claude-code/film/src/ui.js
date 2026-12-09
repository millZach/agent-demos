// Player controls: play/pause, scrubber, six shot buttons, the viewer's own
// chrono-pulse and free orbit.
export function setupUi(control, { shots, duration }) {
  const $ = (id) => document.getElementById(id);
  const stage = $('stage'), canvas = $('view'), bar = $('controls');
  const play = $('play'), seek = $('seek'), clock = $('clock'), pulse = $('pulse'), orbitBtn = $('orbit');
  const caption = $('caption'), shotBar = $('shots');
  const { state, orbit } = control;

  const buttons = shots.map((shot, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.innerHTML = `<kbd>${i + 1}</kbd><span>${shot.short}</span>`;
    b.title = `${shot.name} (${shot.t}s)`;
    b.addEventListener('click', () => { control.seek(shot.t); state.playing = true; });
    shotBar.append(b);
    return b;
  });

  const ticks = shots.slice(1).map((s) => {
    const mark = document.createElement('i');
    mark.style.left = `${(s.t / duration) * 100}%`;
    return mark;
  });
  $('ticks').append(...ticks);

  play.addEventListener('click', () => control.play());
  pulse.addEventListener('click', () => control.pulse());
  orbitBtn.addEventListener('click', () => control.toggleOrbit());
  $('full').addEventListener('click', () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else stage.requestFullscreen?.();
  });
  seek.addEventListener('input', () => { control.seek(Number(seek.value)); state.playing = false; });

  let drag = null;
  canvas.addEventListener('pointerdown', (e) => {
    drag = { x: e.clientX, y: e.clientY, moved: 0 };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    drag.moved += Math.abs(dx) + Math.abs(dy);
    drag.x = e.clientX;
    drag.y = e.clientY;
    if (orbit.on) orbit.rotate(dx, dy);
  });
  canvas.addEventListener('pointerup', () => {
    if (drag && drag.moved < 6) control.play();
    drag = null;
  });
  canvas.addEventListener('pointercancel', () => { drag = null; });
  canvas.addEventListener('wheel', (e) => {
    if (!orbit.on) return;
    e.preventDefault();
    orbit.zoom(e.deltaY);
  }, { passive: false });

  window.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (e.code === 'Space') control.play();
    else if (k === 'p') control.pulse();
    else if (k === 'o') control.toggleOrbit();
    else if (k === 'f') $('full').click();
    else if (k === 'arrowleft') control.seek(state.t - 1);
    else if (k === 'arrowright') control.seek(state.t + 1);
    else if (k >= '1' && k <= '6') { control.seek(shots[k - 1].t); state.playing = true; }
    else return;
    e.preventDefault();
    wake();
  });

  // Controls rest out of the way while the film plays.
  let idle = 0;
  const wake = () => {
    stage.classList.remove('idle');
    clearTimeout(idle);
    idle = setTimeout(() => {
      if (state.playing && !bar.matches(':hover') && !bar.contains(document.activeElement)) stage.classList.add('idle');
    }, 2600);
  };
  stage.addEventListener('pointermove', wake);
  stage.addEventListener('pointerdown', wake);
  bar.addEventListener('pointerup', () => document.activeElement?.blur?.());
  wake();

  let shown = -1;
  return {
    sync() {
      if (document.activeElement !== seek) seek.value = state.t.toFixed(2);
      seek.style.setProperty('--at', `${(state.t / duration) * 100}%`);
      clock.textContent = `${state.t.toFixed(1).padStart(4, '0')} / ${duration}s`;
      const label = state.playing ? 'Pause' : state.t >= duration ? 'Replay' : 'Play';
      if (play.textContent !== label) play.textContent = label;
      if (!state.playing) stage.classList.remove('idle');
      orbitBtn.setAttribute('aria-pressed', String(orbit.on));
      canvas.classList.toggle('orbiting', orbit.on);
      let i = 0;
      while (i < shots.length - 1 && state.t >= shots[i + 1].t) i++;
      if (i !== shown) {
        shown = i;
        buttons.forEach((b, j) => b.classList.toggle('on', i === j));
        caption.textContent = shots[i].name;
      }
      const into = state.t - shots[i].t;
      caption.style.opacity = orbit.on ? 0 : Math.max(0, Math.min((into - 0.25) / 0.6, (3.6 - into) / 0.8, 1));
    },
  };
}
