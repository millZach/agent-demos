# Order: music for three short films, "If they had painted it"

Each film is 21.4 s. A famous painting is shown, then it melts, stroke by stroke, into how four other artists might have painted it. The musical idea is the same as the picture idea: ONE simple, memorable melody that never stops, but every artist takes it over with another instrument. The change is a smooth hand-over (the old instrument fades while the new one is already playing), never a cut, never a new song.

Hand-overs (all three films): 2.7 to 4.8 s, 7.2 to 9.3 s, 11.7 to 13.8 s, 16.2 to 18.3 s. The last artist plays from 18.3 to the end; last note rings out and is gone at 21.4 s.

Use the Sound plugin (skill audiogen:generate-audio). Write only into `sound/`. Start no subagents. No API key, no paid service.

Taste of the client: slow to medium (60 to 80 beats a minute), instrumental, real acoustic instruments, warm room, beautiful and a little emotional. No voices, no drums kit, no synth, no trailer booms, no risers. Music starts at once, no silent beginning.

Two versions per film, 48 kHz stereo WAV, exactly 21.4 s (generate a little longer if needed and trim with a natural ending, no hard cut):

1. `starry-A.wav`: solo cello and soft piano (Van Gogh) > harp and flute (Monet) > koto and shakuhachi (Hokusai) > slow, dreamy, slightly bent music box and glass harmonica (Dalí) > full warm string orchestra with golden bells (Klimt). Night, wonder, turning.
2. `starry-B.wav`: the same journey built on a handpan that plays all the time, the other instruments join it one after the other.
3. `mona-A.wav`: solo lute (Leonardo) > small chamber organ or viola da gamba with harpsichord (Vermeer) > passionate solo violin (Van Gogh) > Mexican nylon guitar and soft marimba (Kahlo) > angular, playful clarinet and pizzicato strings (Picasso). Intimate, with a small smile.
4. `mona-B.wav`: the same journey on solo piano with a quiet string quartet, the playing style changes with every artist.
5. `wave-A.wav`: koto and deep, soft taiko-like pulse (Hokusai) > swelling strings and french horn (Turner) > light, dotted pizzicato and celesta (Seurat) > bright, dancing vibraphone and upright bass (Matisse) > free late-night jazz piano and brushed cymbal, building to one last big chord (Pollock). The whole piece rises like a wave.
6. `wave-B.wav`: the same journey on handpan and low strings.

Listen to every result yourself. Redo the weak ones once. The melody must stay recognisable and the hand-overs must be near the times above (within about half a second). If one generation cannot do all hand-overs, make the parts separately in the same key and tempo and cross-fade them yourself with ffmpeg.

Finish with one line per file: what works, what is weak, measured length and peak level. Be honest.
