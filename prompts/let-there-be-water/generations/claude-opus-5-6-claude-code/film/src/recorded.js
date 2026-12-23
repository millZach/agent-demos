// Not every device can simulate the water. Those that can't get the recorded film on the same page, with a line about why.
const FILM = 'https://millzach.github.io/agent-demos/let-there-be-water.mp4', $ = id => document.getElementById(id);

/** Show it from the start, or let it go on from second `at` of the film. */
export function recorded(head, text, at = 0) {
  const v = $('film'); $('head').textContent = head; $('text').textContent = text; v.poster = './poster.jpg'; v.src = at ? `${FILM}#t=${at.toFixed(1)}` : FILM;
  document.body.classList.remove('quiet'); document.body.dataset.state = 'message'; if (at) v.play().catch(() => {});
}

/** Phones and tablets. The water takes about 3 GB of graphics memory, and a phone closes a page that asks for that much. */
export const handheld = () => !!navigator.userAgentData?.mobile || /iPhone|iPad|Android/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1) || matchMedia('(hover: none) and (pointer: coarse)').matches;
