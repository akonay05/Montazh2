import React, { useEffect, useState } from 'react';
import { AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import '@fontsource/roboto-condensed/800.css';
import '@fontsource/cormorant-garamond/600-italic.css';
import { SCENE, SLIDES, W, H } from './scenes';
import { clamp, ease } from './lib.js';

const OLIVE = '#5E6F35', CREAM = '#F3ECDD';
const LIFT = 300; // scenes are moved up so the text sits on the lower third

// Oil-paint look: brush-edge displacement + streaky impasto lighting multiplied over the image.
const oilFilter = (seed: number) => `
<filter id="oil" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="2" seed="${seed}" result="n1"/>
  <feDisplacementMap in="SourceGraphic" in2="n1" scale="11" xChannelSelector="R" yChannelSelector="G" result="d1"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.11 0.018" numOctaves="3" seed="${seed + 7}" result="n2"/>
  <feDisplacementMap in="d1" in2="n2" scale="6" xChannelSelector="R" yChannelSelector="G" result="d2"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.025 0.16" numOctaves="2" seed="${seed + 3}" result="n3"/>
  <feDiffuseLighting in="n3" surfaceScale="1.5" lighting-color="#ffffff" result="lit"><feDistantLight azimuth="225" elevation="48"/></feDiffuseLighting>
  <feComposite in="d2" in2="lit" operator="arithmetic" k1="1.18" k2="0" k3="0" k4="0" result="tex"/>
  <feComposite in="tex" in2="SourceGraphic" operator="in"/>
</filter>
<filter id="canvas" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="4" result="g"/>
  <feColorMatrix in="g" type="matrix" values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .4  0 0 0 .08 0"/>
</filter>`;

export const Reel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all([
      document.fonts.load('800 80px "Roboto Condensed"', 'ӘҒҚҢӨҰҮІ'),
      document.fonts.load('italic 600 80px "Cormorant Garamond"', 'әғқңөұүі'),
    ]).then(() => continueRender(handle));
  }, [handle]);

  let i = SLIDES.findIndex(s => t >= s.start && t < s.end);
  if (i < 0) i = SLIDES.length - 1;
  const sl = SLIDES[i], u = clamp((t - sl.start) / sl.d), lt = t - sl.start;
  const z = 1 + 0.045 * u;
  const svg = `<defs>${oilFilter(11 + i * 5)}</defs>
    <g filter="url(#oil)"><g transform="translate(540,${1150 - LIFT}) scale(${1.1 * z}) translate(-540,-1150)">${SCENE[sl.k as keyof typeof SCENE](t, u)}</g></g>
    <rect width="${W}" height="${H}" filter="url(#canvas)"/>`;

  // text animation
  const plate = ease((lt - 0.05) / 0.35);
  const words = sl.box.toUpperCase().split(' ');
  const lineA = ease((lt - 0.45 - words.length * 0.05) / 0.4);
  const fade = i === SLIDES.length - 1 ? 1 : 1 - ease((lt - sl.d + 0.2) / 0.2);
  const cut = i > 0 ? 1 - ease(lt / 0.3) : 0;
  const boxSize = sl.k === 'hook' ? 104 : sl.k === 'end' ? 120 : sl.box.length > 26 ? 80 : 96;

  return (
    <AbsoluteFill style={{ backgroundColor: '#1d2015' }}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: 'absolute' }} dangerouslySetInnerHTML={{ __html: svg }} />
      {/* dark olive fade under the text, like the reference */}
      <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(20,22,12,0) 52%, rgba(20,22,12,.75) 70%, rgba(20,22,12,.95) 100%)' }} />
      {/* soft cream dip between slides */}
      <AbsoluteFill style={{ background: CREAM, opacity: cut * 0.35 }} />
      {/* progress */}
      <div style={{ position: 'absolute', top: 120, left: 90, right: 90, display: 'flex', gap: 14, opacity: i >= 1 && i <= 5 ? 1 : 0 }}>
        {SLIDES.slice(1, 6).map((s, k) => (
          <div key={k} style={{ flex: 1, height: 8, borderRadius: 4, background: 'rgba(243,236,221,.35)', overflow: 'hidden' }}>
            <div style={{ height: '100%', background: CREAM, transform: `scaleX(${clamp((t - s.start) / s.d)})`, transformOrigin: 'left' }} />
          </div>
        ))}
      </div>
      <div style={{ position: 'absolute', left: 64, right: 150, bottom: 330, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', opacity: fade }}>
        {sl.num ? (
          <div style={{ fontFamily: 'Cormorant Garamond', fontStyle: 'italic', fontWeight: 600, fontSize: 84, color: CREAM, lineHeight: 1, marginBottom: 14, opacity: plate, transform: `translateX(${(1 - plate) * -40}px)` }}>{sl.num}</div>
        ) : null}
        <div style={{ background: OLIVE, padding: '22px 34px 26px', clipPath: `inset(0 ${(1 - plate) * 100}% 0 0)`, boxShadow: '0 10px 30px rgba(0,0,0,.25)' }}>
          <div style={{ fontFamily: 'Roboto Condensed', fontWeight: 800, fontSize: boxSize, lineHeight: 1.04, color: CREAM, letterSpacing: 1 }}>
            {words.map((w, k) => {
              const a = ease((lt - 0.2 - k * 0.05) / 0.3);
              return <span key={k} style={{ display: 'inline-block', marginRight: '0.24em', opacity: a, transform: `translateY(${(1 - a) * 30}px)` }}>{w}</span>;
            })}
          </div>
        </div>
        <div style={{ fontFamily: 'Cormorant Garamond', fontStyle: 'italic', fontWeight: 600, fontSize: sl.k === 'end' ? 70 : 88, lineHeight: 1.08, color: CREAM, marginTop: 22, opacity: lineA, transform: `translateY(${(1 - lineA) * 24}px)`, textShadow: '0 2px 12px rgba(0,0,0,.4)' }}>{sl.line}</div>
      </div>
      <Audio src={staticFile('music.wav')} volume={0.9} />
    </AbsoluteFill>
  );
};
