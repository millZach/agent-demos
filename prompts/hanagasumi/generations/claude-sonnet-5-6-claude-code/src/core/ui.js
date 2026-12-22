// Small viewpoint panel.
export function createUI({ views, controls, clock, quality, setQuality }) {
  const el = document.getElementById('ui');
  el.hidden = false;
  const button = (label, onClick) => { const b = document.createElement('button'); b.textContent = label; b.onclick = () => { onClick(b); b.blur(); }; return b; };
  const toggle = button('–', (b) => { el.classList.toggle('min'); b.textContent = el.classList.contains('min') ? '花' : '–'; });
  toggle.id = 'toggle';
  toggle.title = 'Show or hide this panel';
  const title = document.createElement('h2');
  title.textContent = '花の浮島 · Floating Sakura City';
  const list = document.createElement('div');
  list.className = 'row';
  for (const view of Object.values(views)) if (view.label) list.append(button(view.label, () => controls.setView(view, 2.6)));
  const tools = document.createElement('div');
  tools.className = 'row';
  tools.style.marginTop = '7px';
  const fly = button('Free fly (F)', () => controls.setMode(controls.mode === 'fly' ? 'orbit' : 'fly'));
  controls.onMode = (m) => fly.classList.toggle('on', m === 'fly');
  const pause = button('Pause time', (b) => { clock.playing = !clock.playing; b.textContent = clock.playing ? 'Pause time' : 'Play time'; });
  const select = document.createElement('select');
  for (const q of ['medium', 'high', 'ultra']) select.add(new Option(`Quality: ${q}`, q, false, q === quality));
  select.onchange = () => { setQuality(select.value); select.blur(); };
  tools.append(fly, pause, select);
  const hint = document.createElement('div');
  hint.className = 'hint';
  hint.textContent = matchMedia('(pointer: coarse)').matches
    ? 'Drag to look around, pinch to zoom, drag with two fingers to pan.'
    : 'Drag to look around, scroll to zoom, right-drag to pan. WASD moves, Q and E go down and up, Shift is faster.';
  el.append(toggle, title, list, tools, hint);
  if (innerWidth < 720) toggle.click();
  return el;
}
