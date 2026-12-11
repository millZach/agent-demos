// The same 129 heights drive the skyline, program, plot, story and score.
const Line = (() => {
  const count = 129;
  const clamp = x => Math.max(0, Math.min(1, x));
  const mix = (a, b, t) => a + (b - a) * t;
  function sample(points, t) {
    const i = clamp(t) * (points.length - 1);
    return mix(points[Math.floor(i)], points[Math.ceil(i)], i % 1);
  }
  function smooth(points, passes=1) {
    let p = points.slice();
    for (let j = 0; j < passes; j++) {
      p = p.map((v,i) => (p[i-1] ?? v)*.25 + .5*v + .25*(p[i+1] ?? v));
    }
    return p;
  }
  function fromKnots(pairs) {
    return Array.from({length: count}, (_, i) => {
      const t = i / (count-1);
      const k = Math.max(1, pairs.findIndex(p => p[0] >= t));
      const [a, b] = pairs[k-1], [c, d] = pairs[k];
      return mix(b, d, (t-a) / (c-a));
    });
  }
  const original = fromKnots([[0,.04],[.047,.15],[.09,.18],[.132,.23],[.18,.33],[.21,.31],
    [.28,.5],[.31,.52],[.344,.47],[.385,.55],[.415,.53],[.47,.69],[.492,.74],
    [.545,.66],[.58,.75],[.601,.77],[.644,.88],[.663,.9],[.68,.874],[.701,.88],
    [.728,.79],[.77,.73],[.792,.744],[.827,.69],[.87,.58],[.90,.532],[.954,.6],[1,.72]]);
  function random() {
    const pts = Array.from({length:11},(_,i)=>[i/10, .11 + Math.random() * .83]);
    return smooth(fromKnots(pts),6);
  }
  function stats(p) {
    const top = Math.max(...p), low = Math.min(...p);
    const slopes = p.slice(1).map((v,i) => (v-p[i]) * (p.length-1));
    return {
      top, low, span: top-low, summit: p.indexOf(top), finish: p.at(-1) - p[0],
      climb: slopes.indexOf(Math.max(...slopes)) + 1, slopes
    };
  }
  function score(p) {
    const scale = [50,53,55,57,60,62,65,67,69,72,74];
    return Array.from({length:16}, (_,i) => {
      const v = sample(p, i/15);
      const midi = scale[Math.round(v * (scale.length - 1))];
      return { v, midi, hz: 440 * 2 ** ((midi-69) / 12) };
    });
  }
  // The code view draws these paths, and exports the exact same function.
  function contours(ctx, heights, layers, x, y, width, height) {
    ctx.save();
    ctx.translate(x, y);
    ctx.lineJoin = 'round';
    for (let row = 0; row < layers; row++) {
      const depth = row / (layers - 1);
      ctx.beginPath();
      heights.forEach((v, i) => {
        const u = i / (heights.length - 1);
        const offset = width * .15 * depth;
        const px = u * width * .85 + offset;
        const py = height * (.54 + .46 * depth - v * .54 * (1 - .8 * depth));
        ctx.lineTo(px, py);
      });
      ctx.lineWidth = row === 0 ? 2.3 : 1;
      ctx.strokeStyle = row === 0 ? '#e5431c' : '#184344';
      ctx.stroke();
    }
    ctx.restore();
  }
  return {count, original, clamp, mix, sample, random, fromKnots, smooth, stats, score, contours};
})();
