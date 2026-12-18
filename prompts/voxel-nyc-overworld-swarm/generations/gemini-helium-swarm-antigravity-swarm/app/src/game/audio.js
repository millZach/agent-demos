// Pure Web Audio API Procedural NYC Sunrise Soundscape Engine
// Zero external audio assets — initializes cleanly on first user gesture.

function clamp(v, min, max) {
  return v < min ? min : v > max ? max : v;
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

// Gaussian-like bell curve peaking at 1.0 at center
function bell(x, center, halfWidth) {
  const d = (x - center) / halfWidth;
  return Math.exp(-d * d * 2.2);
}

function wrapHours(h) {
  const m = h % 24;
  return m < 0 ? m + 24 : m;
}

function extractPos(camPos) {
  if (!camPos) return { x: 224, y: 40, z: 320 };
  if (Array.isArray(camPos)) {
    return {
      x: Number.isFinite(camPos[0]) ? camPos[0] : 224,
      y: Number.isFinite(camPos[1]) ? camPos[1] : 40,
      z: Number.isFinite(camPos[2]) ? camPos[2] : 320,
    };
  }
  return {
    x: Number.isFinite(camPos.x) ? camPos.x : 224,
    y: Number.isFinite(camPos.y) ? camPos.y : 40,
    z: Number.isFinite(camPos.z) ? camPos.z : 320,
  };
}

// Lush ethereal chord voicings (Dmaj9 <-> Aadd9 <-> Dmaj9/F# shimmer)
const PAD_CHORDS = [
  [73.42, 110.00, 185.00, 220.00, 277.18, 329.63], // Dmaj9: D2, A2, F#3, A3, C#4, E4
  [55.00, 110.00, 164.81, 246.94, 277.18, 329.63], // Aadd9: A1, A2, E3, B3, C#4, E4
  [92.50, 146.83, 185.00, 220.00, 277.18, 369.99], // Dmaj9/F#: F#2, D3, F#3, A3, C#4, F#4
  [55.00, 123.47, 164.81, 220.00, 277.18, 329.63], // Aadd9 open: A1, B2, E3, A3, C#4, E4
];

export class AudioEngine {
  constructor() {
    this._ctx = null;
    this._muted = false;
    this._initialized = false;
    this._disposed = false;

    this._masterGain = null;
    this._compressor = null;
    this._reverb = null;
    this._reverbGain = null;
    this._dryBus = null;

    // Reusable noise buffers
    this._pinkBuffer = null;
    this._brownBuffer = null;
    this._whiteBuffer = null;

    // Continuous ambient graph references
    this._nodesToStop = [];
    this._padVoices = [];
    this._padFilter = null;
    this._padGain = null;
    this._padLfo = null;
    this._padChordIndex = 0;
    this._padChordTimer = 15.0;

    this._cityGain = null;
    this._cityRumbleGain = null;
    this._cityFilter = null;
    this._windGain = null;
    this._windFilter = null;

    this._parkGain = null;
    this._parkBreezeFilter = null;

    this._waterGain = null;
    this._waterShimmerGain = null;
    this._waterFilter = null;

    this._sirenBus = null;
    this._hornBus = null;
    this._sfxBus = null;

    // Spatial state & event schedulers
    this._lastPos = { x: 350, y: 48, z: 485 };
    this._lastTimeOfDay = 6.15;
    this._cityWeight = 0.5;
    this._parkWeight = 0;
    this._waterWeight = 0.4;
    this._brooklynWeight = 0.2;
    this._hornZoneWeight = 0.2;
    this._sunriseWeight = 1.0;

    this._hornTimer = 5.5;
    this._birdTimer = 1.4;
    this._sirenTimer = 7.5;
    this._waterLapTimer = 2.6;
    this._stepParity = 0;
    this._clock = 0;
  }

  get isMuted() {
    return this._muted;
  }

  init() {
    if (this._disposed) return false;

    if (this._initialized && this._ctx) {
      if (this._ctx.state === 'suspended') {
        try {
          const p = this._ctx.resume();
          if (p && typeof p.catch === 'function') p.catch(() => {});
        } catch {
          // Autoplay policy rejected silently
        }
      }
      return this._ctx.state !== 'closed';
    }

    const AudioCtx =
      typeof window !== 'undefined'
        ? window.AudioContext || window.webkitAudioContext
        : null;
    if (!AudioCtx) return false;

    try {
      const ctx = new AudioCtx();
      this._ctx = ctx;

      if (ctx.state === 'suspended') {
        const p = ctx.resume();
        if (p && typeof p.catch === 'function') p.catch(() => {});
      }

      this._createNoiseBuffers(ctx);
      this._buildMasterGraph(ctx);
      this._buildSunrisePad(ctx);
      this._buildUrbanBed(ctx);
      this._buildCentralParkBreeze(ctx);
      this._buildWaterLayer(ctx);

      this._initialized = true;
      this._applyMuteGain(0.08);
      return true;
    } catch {
      this._ctx = null;
      this._initialized = false;
      return false;
    }
  }

  setMuted(muted) {
    this._muted = Boolean(muted);
    this._applyMuteGain(0.08);
  }

  toggleMute() {
    this._muted = !this._muted;
    this._applyMuteGain(0.08);
    return this._muted;
  }

  _applyMuteGain(rampTime = 0.08) {
    if (!this._ctx || !this._masterGain) return;
    const now = this._ctx.currentTime;
    const target = this._muted ? 0.0 : 0.72;
    this._masterGain.gain.cancelScheduledValues(now);
    this._masterGain.gain.setTargetAtTime(target, now, Math.max(0.015, rampTime));
  }

  _createNoiseBuffers(ctx) {
    const sr = ctx.sampleRate;

    // 4s seamlessly looped Pink Noise (Paul Kellet refined filter)
    const pinkLen = Math.floor(sr * 4.0);
    const pinkBuf = ctx.createBuffer(2, pinkLen, sr);
    for (let ch = 0; ch < 2; ch++) {
      const data = pinkBuf.getChannelData(ch);
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < pinkLen; i++) {
        const white = Math.random() * 2 - 1;
        b0 = 0.99886 * b0 + white * 0.0555179;
        b1 = 0.99332 * b1 + white * 0.0750759;
        b2 = 0.96900 * b2 + white * 0.1538520;
        b3 = 0.86650 * b3 + white * 0.3104856;
        b4 = 0.55000 * b4 + white * 0.5329522;
        b5 = -0.7616 * b5 - white * 0.0168980;
        data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.048;
        b6 = white * 0.115926;
      }
      this._crossfadeLoopEdges(data, Math.floor(sr * 0.12));
    }
    this._pinkBuffer = pinkBuf;

    // 4s seamlessly looped Brown Noise (warm urban rumble & gentle water base)
    const brownLen = Math.floor(sr * 4.0);
    const brownBuf = ctx.createBuffer(2, brownLen, sr);
    for (let ch = 0; ch < 2; ch++) {
      const data = brownBuf.getChannelData(ch);
      let last = 0;
      for (let i = 0; i < brownLen; i++) {
        const white = Math.random() * 2 - 1;
        last = (last + 0.025 * white) / 1.025;
        data[i] = clamp(last * 2.8, -0.95, 0.95);
      }
      this._crossfadeLoopEdges(data, Math.floor(sr * 0.16));
    }
    this._brownBuffer = brownBuf;

    // 2s White Noise (percussive SFX & airy shimmer)
    const whiteLen = Math.floor(sr * 2.0);
    const whiteBuf = ctx.createBuffer(1, whiteLen, sr);
    const wData = whiteBuf.getChannelData(0);
    for (let i = 0; i < whiteLen; i++) {
      wData[i] = Math.random() * 2 - 1;
    }
    this._whiteBuffer = whiteBuf;
  }

  _crossfadeLoopEdges(data, fadeLen) {
    const n = data.length;
    const len = Math.min(fadeLen, Math.floor(n / 4));
    for (let i = 0; i < len; i++) {
      const t = i / len;
      data[i] = data[i] * t + data[n - len + i] * (1 - t);
    }
  }

  _createReverbImpulse(ctx, seconds = 2.8, decay = 2.6) {
    const sr = ctx.sampleRate;
    const length = Math.floor(sr * seconds);
    const ir = ctx.createBuffer(2, length, sr);
    for (let ch = 0; ch < 2; ch++) {
      const data = ir.getChannelData(ch);
      let lp = 0;
      for (let i = 0; i < length; i++) {
        const progress = i / length;
        const env = Math.pow(1 - progress, decay);
        // Subtle pre-delay swell for open-air city canyon feel
        const pre = progress < 0.015 ? progress / 0.015 : 1.0;
        const white = Math.random() * 2 - 1;
        // Progressive high-frequency air absorption damping
        const damp = 0.25 + (1 - progress) * 0.38;
        lp += (white - lp) * damp;
        data[i] = lp * env * pre * 0.42;
      }
    }
    return ir;
  }

  _buildMasterGraph(ctx) {
    this._masterGain = ctx.createGain();
    this._masterGain.gain.value = 0.0;

    this._compressor = ctx.createDynamicsCompressor();
    this._compressor.threshold.value = -14;
    this._compressor.knee.value = 18;
    this._compressor.ratio.value = 3.5;
    this._compressor.attack.value = 0.012;
    this._compressor.release.value = 0.22;

    this._masterGain.connect(this._compressor);
    this._compressor.connect(ctx.destination);

    this._dryBus = ctx.createGain();
    this._dryBus.gain.value = 1.0;
    this._dryBus.connect(this._masterGain);

    // Warm atmospheric canyon reverb send
    this._reverb = ctx.createConvolver();
    this._reverb.buffer = this._createReverbImpulse(ctx, 3.0, 2.7);
    const reverbTone = ctx.createBiquadFilter();
    reverbTone.type = 'lowpass';
    reverbTone.frequency.value = 3100;
    reverbTone.Q.value = 0.5;
    this._reverbGain = ctx.createGain();
    this._reverbGain.gain.value = 0.58;

    this._reverb.connect(reverbTone);
    reverbTone.connect(this._reverbGain);
    this._reverbGain.connect(this._masterGain);

    // Dedicated sub-buses
    this._hornBus = ctx.createGain();
    this._hornBus.gain.value = 0.65;
    this._hornBus.connect(this._dryBus);
    const hornRevSend = ctx.createGain();
    hornRevSend.gain.value = 0.85;
    this._hornBus.connect(hornRevSend);
    hornRevSend.connect(this._reverb);

    this._sirenBus = ctx.createGain();
    this._sirenBus.gain.value = 0.55;
    const sirenDry = ctx.createGain();
    sirenDry.gain.value = 0.35;
    const sirenWet = ctx.createGain();
    sirenWet.gain.value = 0.95;
    this._sirenBus.connect(sirenDry);
    sirenDry.connect(this._dryBus);
    this._sirenBus.connect(sirenWet);
    sirenWet.connect(this._reverb);

    this._sfxBus = ctx.createGain();
    this._sfxBus.gain.value = 0.85;
    this._sfxBus.connect(this._dryBus);
    const sfxWet = ctx.createGain();
    sfxWet.gain.value = 0.14;
    this._sfxBus.connect(sfxWet);
    sfxWet.connect(this._reverb);
  }

  _buildSunrisePad(ctx) {
    this._padFilter = ctx.createBiquadFilter();
    this._padFilter.type = 'lowpass';
    this._padFilter.frequency.value = 680;
    this._padFilter.Q.value = 1.15;

    this._padGain = ctx.createGain();
    this._padGain.gain.value = 0.0;

    // Slow breathing filter LFO
    this._padLfo = ctx.createOscillator();
    this._padLfo.type = 'sine';
    this._padLfo.frequency.value = 0.052;
    const lfoDepth = ctx.createGain();
    lfoDepth.gain.value = 260;
    this._padLfo.connect(lfoDepth);
    lfoDepth.connect(this._padFilter.frequency);
    this._padLfo.start();
    this._nodesToStop.push(this._padLfo);

    // Rich choir-like mix: soft dry warmth + wide reverb halo
    const padDry = ctx.createGain();
    padDry.gain.value = 0.32;
    const padWet = ctx.createGain();
    padWet.gain.value = 0.88;

    this._padFilter.connect(this._padGain);
    this._padGain.connect(padDry);
    padDry.connect(this._dryBus);
    this._padGain.connect(padWet);
    padWet.connect(this._reverb);

    // 6-voice detuned sine + triangle choir (Dmaj9 / Aadd9 voicings)
    const baseChord = PAD_CHORDS[0];
    const voiceLevels = [0.22, 0.17, 0.13, 0.11, 0.10, 0.09];
    const voicePans = [0.0, -0.25, 0.35, -0.45, 0.52, -0.18];

    for (let i = 0; i < baseChord.length; i++) {
      const freq = baseChord[i];
      const vGain = ctx.createGain();
      vGain.gain.value = voiceLevels[i];

      let dest = this._padFilter;
      if (typeof ctx.createStereoPanner === 'function') {
        const pan = ctx.createStereoPanner();
        pan.pan.value = voicePans[i];
        vGain.connect(pan);
        pan.connect(this._padFilter);
      } else {
        vGain.connect(dest);
      }

      const oscA = ctx.createOscillator();
      oscA.type = i < 2 ? 'sine' : 'triangle';
      oscA.frequency.value = freq;
      oscA.detune.value = (i % 2 === 0 ? 1 : -1) * (4.5 + i * 0.8);

      const oscB = ctx.createOscillator();
      oscB.type = 'sine';
      oscB.frequency.value = freq;
      oscB.detune.value = (i % 2 === 0 ? -1 : 1) * (5.5 + i * 0.7);

      const subGainA = ctx.createGain();
      subGainA.gain.value = i < 2 ? 0.65 : 0.32;
      const subGainB = ctx.createGain();
      subGainB.gain.value = 0.68;

      oscA.connect(subGainA);
      oscB.connect(subGainB);
      subGainA.connect(vGain);
      subGainB.connect(vGain);

      // Gentle individual harmonic swell LFO for organic choral breath
      const breath = ctx.createOscillator();
      breath.type = 'sine';
      breath.frequency.value = 0.04 + i * 0.011;
      const breathAmp = ctx.createGain();
      breathAmp.gain.value = voiceLevels[i] * 0.28;
      breath.connect(breathAmp);
      breathAmp.connect(vGain.gain);

      oscA.start();
      oscB.start();
      breath.start();
      this._nodesToStop.push(oscA, oscB, breath);

      this._padVoices.push({ oscA, oscB });
    }
  }

  _buildUrbanBed(ctx) {
    // Distant NYC traffic pink-noise breeze
    const citySrc = ctx.createBufferSource();
    citySrc.buffer = this._pinkBuffer;
    citySrc.loop = true;

    this._cityFilter = ctx.createBiquadFilter();
    this._cityFilter.type = 'bandpass';
    this._cityFilter.frequency.value = 410;
    this._cityFilter.Q.value = 0.55;

    this._cityGain = ctx.createGain();
    this._cityGain.gain.value = 0.0;

    citySrc.connect(this._cityFilter);
    this._cityFilter.connect(this._cityGain);
    this._cityGain.connect(this._dryBus);
    const cityWet = ctx.createGain();
    cityWet.gain.value = 0.22;
    this._cityGain.connect(cityWet);
    cityWet.connect(this._reverb);
    citySrc.start();
    this._nodesToStop.push(citySrc);

    // Low distant avenue rumble (brown noise)
    const rumbleSrc = ctx.createBufferSource();
    rumbleSrc.buffer = this._brownBuffer;
    rumbleSrc.loop = true;

    const rumbleLp = ctx.createBiquadFilter();
    rumbleLp.type = 'lowpass';
    rumbleLp.frequency.value = 145;
    rumbleLp.Q.value = 0.7;

    this._cityRumbleGain = ctx.createGain();
    this._cityRumbleGain.gain.value = 0.0;

    rumbleSrc.connect(rumbleLp);
    rumbleLp.connect(this._cityRumbleGain);
    this._cityRumbleGain.connect(this._dryBus);
    rumbleSrc.start();
    this._nodesToStop.push(rumbleSrc);

    // High-altitude skyscraper wind shimmer
    const windSrc = ctx.createBufferSource();
    windSrc.buffer = this._pinkBuffer;
    windSrc.loop = true;

    this._windFilter = ctx.createBiquadFilter();
    this._windFilter.type = 'bandpass';
    this._windFilter.frequency.value = 820;
    this._windFilter.Q.value = 1.4;

    this._windGain = ctx.createGain();
    this._windGain.gain.value = 0.0;

    windSrc.connect(this._windFilter);
    this._windFilter.connect(this._windGain);
    this._windGain.connect(this._dryBus);
    const windWet = ctx.createGain();
    windWet.gain.value = 0.35;
    this._windGain.connect(windWet);
    windWet.connect(this._reverb);
    windSrc.start();
    this._nodesToStop.push(windSrc);
  }

  _buildCentralParkBreeze(ctx) {
    const src = ctx.createBufferSource();
    src.buffer = this._pinkBuffer;
    src.loop = true;

    this._parkBreezeFilter = ctx.createBiquadFilter();
    this._parkBreezeFilter.type = 'bandpass';
    this._parkBreezeFilter.frequency.value = 1850;
    this._parkBreezeFilter.Q.value = 0.85;

    const hp = ctx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = 650;

    this._parkGain = ctx.createGain();
    this._parkGain.gain.value = 0.0;

    src.connect(hp);
    hp.connect(this._parkBreezeFilter);
    this._parkBreezeFilter.connect(this._parkGain);
    this._parkGain.connect(this._dryBus);

    const parkWet = ctx.createGain();
    parkWet.gain.value = 0.38;
    this._parkGain.connect(parkWet);
    parkWet.connect(this._reverb);

    src.start();
    this._nodesToStop.push(src);
  }

  _buildWaterLayer(ctx) {
    // Deep gentle river lap base
    const baseSrc = ctx.createBufferSource();
    baseSrc.buffer = this._brownBuffer;
    baseSrc.loop = true;

    this._waterFilter = ctx.createBiquadFilter();
    this._waterFilter.type = 'lowpass';
    this._waterFilter.frequency.value = 380;
    this._waterFilter.Q.value = 0.9;

    this._waterGain = ctx.createGain();
    this._waterGain.gain.value = 0.0;

    baseSrc.connect(this._waterFilter);
    this._waterFilter.connect(this._waterGain);
    this._waterGain.connect(this._dryBus);
    baseSrc.start();
    this._nodesToStop.push(baseSrc);

    // Sparkling surface wash shimmer
    const washSrc = ctx.createBufferSource();
    washSrc.buffer = this._pinkBuffer;
    washSrc.loop = true;

    const washBp = ctx.createBiquadFilter();
    washBp.type = 'bandpass';
    washBp.frequency.value = 1050;
    washBp.Q.value = 0.7;

    this._waterShimmerGain = ctx.createGain();
    this._waterShimmerGain.gain.value = 0.0;

    washSrc.connect(washBp);
    washBp.connect(this._waterShimmerGain);
    this._waterShimmerGain.connect(this._dryBus);
    const wWet = ctx.createGain();
    wWet.gain.value = 0.28;
    this._waterShimmerGain.connect(wWet);
    wWet.connect(this._reverb);
    washSrc.start();
    this._nodesToStop.push(washSrc);
  }

  update(dt, camPos, timeOfDay = 6.15) {
    if (this._disposed) return;

    const safeDt = clamp(Number.isFinite(dt) ? dt : 0.016, 0, 0.1);
    const pos = extractPos(camPos);
    const hour = wrapHours(Number.isFinite(timeOfDay) ? timeOfDay : 6.15);

    this._lastPos = pos;
    this._lastTimeOfDay = hour;
    this._clock += safeDt;

    this._computeSpatialWeights(pos, hour);

    if (!this._initialized || !this._ctx || this._ctx.state !== 'running') {
      return;
    }

    const ctx = this._ctx;
    const now = ctx.currentTime;

    // 1. Ethereal Golden Sunrise Ambient Pad
    this._padChordTimer -= safeDt;
    if (this._padChordTimer <= 0) {
      this._padChordTimer = 15.0 + Math.random() * 5.0;
      this._padChordIndex = (this._padChordIndex + 1) % PAD_CHORDS.length;
      const chord = PAD_CHORDS[this._padChordIndex];
      for (let i = 0; i < this._padVoices.length; i++) {
        this._padVoices[i].oscA.frequency.setTargetAtTime(chord[i], now, 2.3);
        this._padVoices[i].oscB.frequency.setTargetAtTime(chord[i], now, 2.3);
      }
    }

    // Swell emotionally during golden sunrise (5.5..7.5) & sunset (17.5..19.5)
    const altitudeBoost = lerp(0.88, 1.25, smoothstep(18, 85, pos.y));
    const padTarget = lerp(0.055, 0.24, this._sunriseWeight) * altitudeBoost;
    const padCutoff = lerp(470, 1180, this._sunriseWeight) + Math.sin(this._clock * 0.24) * 90;
    this._padGain.gain.setTargetAtTime(padTarget, now, 0.45);
    this._padFilter.frequency.setTargetAtTime(clamp(padCutoff, 260, 1800), now, 0.6);

    // 2. Living NYC Urban Bed + High-Altitude Wind
    const waveCity = 0.86 + 0.14 * Math.sin(this._clock * 0.37) + 0.08 * Math.sin(this._clock * 0.91);
    const cityBase = this._cityWeight * waveCity * (hour >= 1 && hour <= 4.5 ? 0.52 : 1.0);
    this._cityGain.gain.setTargetAtTime(cityBase * 0.22, now, 0.25);
    this._cityRumbleGain.gain.setTargetAtTime(cityBase * 0.16, now, 0.3);
    this._cityFilter.frequency.setTargetAtTime(
      340 + this._hornZoneWeight * 160 + Math.sin(this._clock * 0.21) * 55,
      now,
      0.5
    );

    const windWeight = smoothstep(28, 92, pos.y);
    const windPulse = 0.72 + 0.28 * Math.sin(this._clock * 0.43 + 1.2);
    this._windGain.gain.setTargetAtTime(windWeight * windPulse * 0.11, now, 0.35);
    this._windFilter.frequency.setTargetAtTime(640 + windPulse * 360 + windWeight * 220, now, 0.4);

    // 3. Central Park Dawn Nature Layer
    const leafSwell = 0.65 + 0.35 * Math.sin(this._clock * 0.58) * Math.cos(this._clock * 0.23);
    this._parkGain.gain.setTargetAtTime(this._parkWeight * leafSwell * 0.20, now, 0.3);
    this._parkBreezeFilter.frequency.setTargetAtTime(
      1400 + leafSwell * 950,
      now,
      0.35
    );

    // 4. East River / Hudson / Harbor Water Layer
    const waveA = 0.5 + 0.5 * Math.sin(this._clock * 0.85);
    const waveB = 0.5 + 0.5 * Math.sin(this._clock * 1.37 + 1.7);
    const lapEnv = 0.42 + 0.38 * waveA + 0.20 * waveB;
    this._waterGain.gain.setTargetAtTime(this._waterWeight * lapEnv * 0.18, now, 0.22);
    this._waterShimmerGain.gain.setTargetAtTime(
      this._waterWeight * (0.25 + 0.75 * waveA * waveA) * 0.12,
      now,
      0.22
    );
    this._waterFilter.frequency.setTargetAtTime(240 + lapEnv * 310, now, 0.3);

    // Discrete spatial sound events (skipped silently while muted to stay clean)
    if (this._muted) return;

    // Occasional distant yellow-cab twin-tone horn near Midtown / Times Square / Downtown
    if (this._hornZoneWeight > 0.18) {
      this._hornTimer -= safeDt * (0.75 + this._hornZoneWeight * 0.75);
      if (this._hornTimer <= 0) {
        const isLateNight = hour >= 1.5 && hour <= 4.5;
        this._hornTimer = (isLateNight ? 13 : 6.5) + Math.random() * 10.5;
        this._triggerTaxiHorn(this._hornZoneWeight * (isLateNight ? 0.55 : 1.0));
      }
    }

    // Delicate Central Park morning birdsong chirps
    if (this._parkWeight > 0.08) {
      const birdActivity =
        bell(hour, 6.8, 3.2) * 1.0 +
        bell(hour, 10.5, 3.0) * 0.65 +
        bell(hour, 18.0, 2.2) * 0.55 +
        0.1;
      this._birdTimer -= safeDt * (0.5 + birdActivity);
      if (this._birdTimer <= 0) {
        this._birdTimer = 1.6 + Math.random() * 3.4;
        this._triggerBirdChirp(this._parkWeight * clamp(birdActivity, 0.15, 1.0));
      }
    }

    // Subtle close-water harmonic lapping plops
    if (this._waterWeight > 0.28 && pos.y < 38) {
      this._waterLapTimer -= safeDt;
      if (this._waterLapTimer <= 0) {
        this._waterLapTimer = 2.0 + Math.random() * 3.2;
        this._triggerWaterLap(this._waterWeight * smoothstep(38, 13, pos.y));
      }
    }

    // Faint atmospheric Brooklyn distant NYPD siren echoing off brick alleys
    if (this._brooklynWeight > 0.15) {
      this._sirenTimer -= safeDt;
      if (this._sirenTimer <= 0) {
        this._sirenTimer = 12.0 + Math.random() * 14.0;
        this._triggerDistantSiren(this._brooklynWeight);
      }
    }
  }

  _computeSpatialWeights(pos, hour) {
    const { x, y, z } = pos;

    // Golden sunrise (5.5..7.5) & warm sunset (17.5..19.5) pad swell
    const sunrisePeak = bell(hour, 6.35, 1.25);
    const sunsetPeak = bell(hour, 18.35, 1.25);
    const dawnGlow = smoothstep(4.6, 5.6, hour) * (1 - smoothstep(7.5, 9.2, hour));
    this._sunriseWeight = clamp(
      Math.max(sunrisePeak, dawnGlow * 0.92, sunsetPeak * 0.95) + 0.08,
      0,
      1
    );

    // Central Park bounds: x=128..255, z=25..223 (soft 34-block feather)
    const parkX = smoothstep(94, 134, x) * (1 - smoothstep(248, 290, x));
    const parkZ = smoothstep(-5, 32, z) * (1 - smoothstep(214, 254, z));
    const centralPark = parkX * parkZ;

    // Surrounding Minecraft Overworld biomes (West Village/Plains, North Hills, East Forest)
    const westOverworld = 1 - smoothstep(-16, 12, x);
    const northOverworld = 1 - smoothstep(-14, 20, z);
    const eastOverworld = smoothstep(444, 476, x);
    const overworldNature = Math.max(westOverworld * 0.88, northOverworld * 0.76, eastOverworld * 0.86);

    const parkAlt = 1 - smoothstep(55, 115, y) * 0.65;
    this._parkWeight = clamp(Math.max(centralPark, overworldNature) * parkAlt, 0, 1);

    // Water bounds: Hudson (x ~ -14..70), East River (x = 315..390), Harbor/MC Ocean (z > 540)
    const hudson = smoothstep(-34, 4, x) * (1 - smoothstep(54, 106, x));
    const eastRiver = smoothstep(285, 322, x) * (1 - smoothstep(382, 416, x));
    const harbor = smoothstep(506, 548, z);
    const waterAlt = 1 - smoothstep(22, 86, y) * 0.72;
    this._waterWeight = clamp(Math.max(hudson, eastRiver, harbor) * waterAlt, 0, 1);

    // Brooklyn proximity (x = 380..452, z = 250..545 — fades softly in East MC Forest & North Hills)
    const bkX = smoothstep(345, 392, x) * (1 - smoothstep(452, 512, x));
    const bkZ = smoothstep(235, 290, z) * (1 - smoothstep(535, 585, z));
    const bkAlt = 1 - smoothstep(52, 115, y) * 0.65;
    this._brooklynWeight = clamp(bkX * bkZ * bkAlt, 0, 1);

    // Midtown / Times Square / Downtown busy horn zone
    const manhattanX = smoothstep(66, 98, x) * (1 - smoothstep(298, 336, x));
    const midtownDownZ = smoothstep(222, 258, z) * (1 - smoothstep(534, 566, z));
    const timesSquareBoost = bell(x, 182, 48) * bell(z, 322, 54) * 0.35;
    const hornAlt = 1 - smoothstep(42, 105, y) * 0.8;
    this._hornZoneWeight = clamp(
      (manhattanX * midtownDownZ * 0.88 + timesSquareBoost) * hornAlt,
      0,
      1
    );

    // General NYC urban bed (strong across Manhattan + Brooklyn, hushed in Central Park & MC Overworld)
    const manhattanZ = smoothstep(-16, 22, z) * (1 - smoothstep(538, 578, z));
    const urbanAlt = 1 - smoothstep(45, 125, y) * 0.7;
    const onLand = clamp(Math.max(manhattanX * manhattanZ, bkX * bkZ * 0.82), 0.12, 1.0);
    this._cityWeight = clamp(onLand * (1 - this._parkWeight * 0.68) * urbanAlt, 0.06, 1.0);
  }

  _createPanner(ctx, panValue) {
    if (typeof ctx.createStereoPanner === 'function') {
      const p = ctx.createStereoPanner();
      p.pan.value = clamp(panValue, -1, 1);
      return p;
    }
    return null;
  }

  _triggerTaxiHorn(intensity) {
    const ctx = this._ctx;
    if (!ctx || !this._hornBus) return;
    const now = ctx.currentTime + 0.02;

    // Gentle distant Manhattan yellow-cab twin-tone horn (classic ~major/minor 3rd)
    const basePairs = [
      [398, 494],
      [412, 506],
      [386, 482],
      [428, 528],
    ];
    const [f1, f2] = basePairs[Math.floor(Math.random() * basePairs.length)];
    const doubleBeep = Math.random() < 0.45;
    const pan = this._createPanner(ctx, (Math.random() * 2 - 1) * 0.75);
    const lp = ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 1150 + Math.random() * 350;
    lp.Q.value = 1.1;

    const env = ctx.createGain();
    env.gain.setValueAtTime(0.0001, now);

    const osc1 = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    osc1.type = 'sawtooth';
    osc2.type = 'triangle';
    osc1.frequency.setValueAtTime(f1, now);
    osc2.frequency.setValueAtTime(f2, now);

    const peak = clamp(intensity * (0.032 + Math.random() * 0.02), 0.008, 0.055);
    let endTime = now;

    if (doubleBeep) {
      env.gain.linearRampToValueAtTime(peak, now + 0.025);
      env.gain.setValueAtTime(peak * 0.85, now + 0.14);
      env.gain.exponentialRampToValueAtTime(0.0001, now + 0.19);
      env.gain.setValueAtTime(0.0001, now + 0.25);
      env.gain.linearRampToValueAtTime(peak * 0.92, now + 0.275);
      env.gain.setValueAtTime(peak * 0.8, now + 0.42);
      env.gain.exponentialRampToValueAtTime(0.0001, now + 0.50);
      endTime = now + 0.54;
    } else {
      const dur = 0.26 + Math.random() * 0.24;
      env.gain.linearRampToValueAtTime(peak, now + 0.03);
      env.gain.setValueAtTime(peak * 0.85, now + dur * 0.72);
      env.gain.exponentialRampToValueAtTime(0.0001, now + dur + 0.08);
      endTime = now + dur + 0.12;
    }

    osc1.connect(lp);
    osc2.connect(lp);
    lp.connect(env);
    if (pan) {
      env.connect(pan);
      pan.connect(this._hornBus);
    } else {
      env.connect(this._hornBus);
    }

    osc1.start(now);
    osc2.start(now);
    osc1.stop(endTime);
    osc2.stop(endTime);

    osc1.onended = () => {
      try {
        osc1.disconnect();
        osc2.disconnect();
        lp.disconnect();
        env.disconnect();
        if (pan) pan.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  _triggerBirdChirp(intensity) {
    const ctx = this._ctx;
    if (!ctx || !this._dryBus) return;
    const now = ctx.currentTime + 0.01;
    const pan = this._createPanner(ctx, (Math.random() * 2 - 1) * 0.85);
    const out = ctx.createGain();
    out.gain.value = clamp(intensity * 0.055, 0.01, 0.065);

    const revSend = ctx.createGain();
    revSend.gain.value = 0.65;
    if (pan) {
      out.connect(pan);
      pan.connect(this._dryBus);
      pan.connect(revSend);
      revSend.connect(this._reverb);
    } else {
      out.connect(this._dryBus);
      out.connect(revSend);
      revSend.connect(this._reverb);
    }

    const species = Math.floor(Math.random() * 3);
    const notes = species === 0 ? 2 + Math.floor(Math.random() * 2) : species === 1 ? 3 : 2;
    let t = now;
    const oscs = [];

    for (let i = 0; i < notes; i++) {
      const osc = ctx.createOscillator();
      const env = ctx.createGain();
      osc.type = species === 2 ? 'triangle' : 'sine';

      let fStart, fPeak, fEnd, dur;
      if (species === 0) {
        // Bright morning sparrow chirp
        fStart = 2800 + Math.random() * 900;
        fPeak = fStart + 900 + Math.random() * 600;
        fEnd = fStart - 250;
        dur = 0.09 + Math.random() * 0.05;
      } else if (species === 1) {
        // Delicate robin melodic phrase
        const motif = [2250, 2680, 2420, 3050];
        fStart = motif[(i + Math.floor(Math.random() * 2)) % motif.length] + Math.random() * 180;
        fPeak = fStart * (i % 2 === 0 ? 1.18 : 0.92);
        fEnd = fStart * 1.04;
        dur = 0.13 + Math.random() * 0.07;
      } else {
        // Soft distant park whistle/dove
        fStart = 1480 + Math.random() * 260;
        fPeak = fStart * 1.14;
        fEnd = fStart * 0.93;
        dur = 0.22 + Math.random() * 0.12;
      }

      osc.frequency.setValueAtTime(fStart, t);
      osc.frequency.exponentialRampToValueAtTime(clamp(fPeak, 400, 6500), t + dur * 0.45);
      osc.frequency.exponentialRampToValueAtTime(clamp(fEnd, 400, 6500), t + dur);

      env.gain.setValueAtTime(0.0001, t);
      env.gain.linearRampToValueAtTime(0.85, t + dur * 0.18);
      env.gain.exponentialRampToValueAtTime(0.0001, t + dur);

      osc.connect(env);
      env.connect(out);
      osc.start(t);
      osc.stop(t + dur + 0.03);
      oscs.push({ osc, env });

      t += dur + 0.055 + Math.random() * 0.075;
    }

    const last = oscs[oscs.length - 1].osc;
    last.onended = () => {
      try {
        for (const item of oscs) {
          item.osc.disconnect();
          item.env.disconnect();
        }
        out.disconnect();
        revSend.disconnect();
        if (pan) pan.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  _triggerWaterLap(intensity) {
    const ctx = this._ctx;
    if (!ctx || !this._pinkBuffer || !this._dryBus) return;
    const now = ctx.currentTime + 0.01;
    const dur = 1.05 + Math.random() * 0.7;

    const src = ctx.createBufferSource();
    src.buffer = this._pinkBuffer;

    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    const startF = 280 + Math.random() * 220;
    bp.frequency.setValueAtTime(startF, now);
    bp.frequency.exponentialRampToValueAtTime(startF * 2.1, now + dur * 0.42);
    bp.frequency.exponentialRampToValueAtTime(startF * 0.75, now + dur);
    bp.Q.value = 1.8;

    const env = ctx.createGain();
    const peak = clamp(intensity * 0.07, 0.01, 0.08);
    env.gain.setValueAtTime(0.0001, now);
    env.gain.linearRampToValueAtTime(peak, now + dur * 0.35);
    env.gain.exponentialRampToValueAtTime(0.0001, now + dur);

    const pan = this._createPanner(ctx, (Math.random() * 2 - 1) * 0.65);

    src.connect(bp);
    bp.connect(env);
    if (pan) {
      env.connect(pan);
      pan.connect(this._dryBus);
    } else {
      env.connect(this._dryBus);
    }

    const offset = Math.random() * Math.max(0.1, this._pinkBuffer.duration - dur - 0.1);
    src.start(now, offset, dur + 0.05);
    src.stop(now + dur + 0.06);
    src.onended = () => {
      try {
        src.disconnect();
        bp.disconnect();
        env.disconnect();
        if (pan) pan.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  _triggerDistantSiren(intensity) {
    const ctx = this._ctx;
    if (!ctx || !this._sirenBus) return;
    const now = ctx.currentTime + 0.02;

    // Distant atmospheric NYC police wail / subtle yelp echoing off Brooklyn brick alleys
    const isYelp = Math.random() < 0.35;
    const dur = isYelp ? 3.2 : 5.2;

    const osc = ctx.createOscillator();
    osc.type = 'triangle';
    const oscHarm = ctx.createOscillator();
    oscHarm.type = 'sine';

    const harmGain = ctx.createGain();
    harmGain.gain.value = 0.28;

    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 920;
    filter.Q.value = 1.4;

    const hp = ctx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = 340;

    const env = ctx.createGain();
    const peak = clamp(intensity * 0.028, 0.006, 0.032);
    env.gain.setValueAtTime(0.0001, now);
    env.gain.linearRampToValueAtTime(peak, now + dur * 0.28);
    env.gain.setValueAtTime(peak * 0.85, now + dur * 0.68);
    env.gain.exponentialRampToValueAtTime(0.0001, now + dur);

    // Classic frequency contour
    if (isYelp) {
      const cycle = 0.36;
      const steps = Math.floor(dur / cycle);
      for (let i = 0; i < steps; i++) {
        const t0 = now + i * cycle;
        osc.frequency.setValueAtTime(590, t0);
        osc.frequency.linearRampToValueAtTime(1120, t0 + cycle * 0.45);
        osc.frequency.linearRampToValueAtTime(610, t0 + cycle);
        oscHarm.frequency.setValueAtTime(1180, t0);
        oscHarm.frequency.linearRampToValueAtTime(2240, t0 + cycle * 0.45);
        oscHarm.frequency.linearRampToValueAtTime(1220, t0 + cycle);
      }
    } else {
      // Classic atmospheric distant NYPD wail
      osc.frequency.setValueAtTime(530, now);
      osc.frequency.exponentialRampToValueAtTime(1040, now + dur * 0.46);
      osc.frequency.exponentialRampToValueAtTime(510, now + dur * 0.96);
      oscHarm.frequency.setValueAtTime(1060, now);
      oscHarm.frequency.exponentialRampToValueAtTime(2080, now + dur * 0.46);
      oscHarm.frequency.exponentialRampToValueAtTime(1020, now + dur * 0.96);
    }

    const pan = this._createPanner(ctx, 0.3 + (Math.random() * 0.55 - 0.15));

    osc.connect(filter);
    oscHarm.connect(harmGain);
    harmGain.connect(filter);
    filter.connect(hp);
    hp.connect(env);
    if (pan) {
      env.connect(pan);
      pan.connect(this._sirenBus);
    } else {
      env.connect(this._sirenBus);
    }

    osc.start(now);
    oscHarm.start(now);
    osc.stop(now + dur + 0.05);
    oscHarm.stop(now + dur + 0.05);

    osc.onended = () => {
      try {
        osc.disconnect();
        oscHarm.disconnect();
        harmGain.disconnect();
        filter.disconnect();
        hp.disconnect();
        env.disconnect();
        if (pan) pan.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  playBlockBreak() {
    if (this._disposed || this._muted) return;
    if (!this._initialized) this.init();
    if (!this._ctx || this._ctx.state !== 'running' || !this._sfxBus) return;

    const ctx = this._ctx;
    const now = ctx.currentTime;
    const pitchJitter = 0.88 + Math.random() * 0.24;

    // Tactile percussive pop (low woody/stone thump)
    const popOsc = ctx.createOscillator();
    popOsc.type = 'triangle';
    popOsc.frequency.setValueAtTime(195 * pitchJitter, now);
    popOsc.frequency.exponentialRampToValueAtTime(68 * pitchJitter, now + 0.075);

    const popGain = ctx.createGain();
    popGain.gain.setValueAtTime(0.001, now);
    popGain.gain.linearRampToValueAtTime(0.28, now + 0.006);
    popGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.085);

    popOsc.connect(popGain);
    popGain.connect(this._sfxBus);

    // Crisp granular crunch burst
    const noiseSrc = ctx.createBufferSource();
    noiseSrc.buffer = this._whiteBuffer;
    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.setValueAtTime(1350 * pitchJitter, now);
    bp.frequency.exponentialRampToValueAtTime(680 * pitchJitter, now + 0.09);
    bp.Q.value = 1.6;

    const nGain = ctx.createGain();
    nGain.gain.setValueAtTime(0.001, now);
    nGain.gain.linearRampToValueAtTime(0.22, now + 0.004);
    nGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.10);

    noiseSrc.connect(bp);
    bp.connect(nGain);
    nGain.connect(this._sfxBus);

    popOsc.start(now);
    noiseSrc.start(now, Math.random() * 1.4, 0.12);
    popOsc.stop(now + 0.1);
    noiseSrc.stop(now + 0.11);

    noiseSrc.onended = () => {
      try {
        popOsc.disconnect();
        popGain.disconnect();
        noiseSrc.disconnect();
        bp.disconnect();
        nGain.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  playBlockPlace() {
    if (this._disposed || this._muted) return;
    if (!this._initialized) this.init();
    if (!this._ctx || this._ctx.state !== 'running' || !this._sfxBus) return;

    const ctx = this._ctx;
    const now = ctx.currentTime;
    const pitchJitter = 0.92 + Math.random() * 0.18;

    // Solid woody/ceramic snap-thud
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(260 * pitchJitter, now);
    osc.frequency.exponentialRampToValueAtTime(118 * pitchJitter, now + 0.055);

    const oscGain = ctx.createGain();
    oscGain.gain.setValueAtTime(0.001, now);
    oscGain.gain.linearRampToValueAtTime(0.3, now + 0.004);
    oscGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.068);

    osc.connect(oscGain);
    oscGain.connect(this._sfxBus);

    // Tight crisp placement tap
    const noiseSrc = ctx.createBufferSource();
    noiseSrc.buffer = this._whiteBuffer;
    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = 1850 * pitchJitter;
    bp.Q.value = 2.1;

    const nGain = ctx.createGain();
    nGain.gain.setValueAtTime(0.001, now);
    nGain.gain.linearRampToValueAtTime(0.14, now + 0.002);
    nGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.042);

    noiseSrc.connect(bp);
    bp.connect(nGain);
    nGain.connect(this._sfxBus);

    osc.start(now);
    noiseSrc.start(now, Math.random() * 1.4, 0.06);
    osc.stop(now + 0.08);
    noiseSrc.stop(now + 0.055);

    osc.onended = () => {
      try {
        osc.disconnect();
        oscGain.disconnect();
        noiseSrc.disconnect();
        bp.disconnect();
        nGain.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  playFootstep() {
    if (this._disposed || this._muted) return;
    if (!this._initialized) this.init();
    if (!this._ctx || this._ctx.state !== 'running' || !this._sfxBus) return;

    const ctx = this._ctx;
    const now = ctx.currentTime;
    this._stepParity = 1 - this._stepParity;
    const parityPitch = this._stepParity === 0 ? 0.96 : 1.05;
    const jitter = 0.93 + Math.random() * 0.14;

    const inPark = this._parkWeight > 0.35;
    const nearWater = this._waterWeight > 0.4 && this._lastPos.y < 19;

    const noiseSrc = ctx.createBufferSource();
    noiseSrc.buffer = inPark ? this._pinkBuffer : this._whiteBuffer;

    const bp = ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = nearWater
      ? 1450 * parityPitch * jitter
      : inPark
      ? 680 * parityPitch * jitter
      : 980 * parityPitch * jitter;
    bp.Q.value = inPark ? 1.1 : 1.75;

    const nGain = ctx.createGain();
    const vol = inPark ? 0.095 : 0.078;
    nGain.gain.setValueAtTime(0.001, now);
    nGain.gain.linearRampToValueAtTime(vol, now + 0.006);
    nGain.gain.exponentialRampToValueAtTime(0.0001, now + (nearWater ? 0.09 : 0.058));

    noiseSrc.connect(bp);
    bp.connect(nGain);
    nGain.connect(this._sfxBus);

    // Subtle heel thud for grounded feel
    const heel = ctx.createOscillator();
    heel.type = 'sine';
    heel.frequency.setValueAtTime(102 * parityPitch, now);
    heel.frequency.exponentialRampToValueAtTime(48, now + 0.048);

    const hGain = ctx.createGain();
    hGain.gain.setValueAtTime(0.001, now);
    hGain.gain.linearRampToValueAtTime(inPark ? 0.055 : 0.085, now + 0.004);
    hGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.052);

    heel.connect(hGain);
    hGain.connect(this._sfxBus);

    noiseSrc.start(now, Math.random() * 1.2, 0.11);
    heel.start(now);
    noiseSrc.stop(now + 0.1);
    heel.stop(now + 0.065);

    noiseSrc.onended = () => {
      try {
        noiseSrc.disconnect();
        bp.disconnect();
        nGain.disconnect();
        heel.disconnect();
        hGain.disconnect();
      } catch {
        // Ignore teardown races
      }
    };
  }

  dispose() {
    if (this._disposed) return;
    this._disposed = true;

    for (const node of this._nodesToStop) {
      try {
        node.stop();
      } catch {
        // Already stopped
      }
      try {
        node.disconnect();
      } catch {
        // Already disconnected
      }
    }
    this._nodesToStop = [];
    this._padVoices = [];

    const ctx = this._ctx;
    this._ctx = null;
    this._initialized = false;

    if (ctx && ctx.state !== 'closed') {
      try {
        const p = ctx.close();
        if (p && typeof p.catch === 'function') p.catch(() => {});
      } catch {
        // Ignore close errors
      }
    }

    this._masterGain = null;
    this._compressor = null;
    this._reverb = null;
    this._reverbGain = null;
    this._dryBus = null;
    this._hornBus = null;
    this._sirenBus = null;
    this._sfxBus = null;
    this._pinkBuffer = null;
    this._brownBuffer = null;
    this._whiteBuffer = null;
  }
}
