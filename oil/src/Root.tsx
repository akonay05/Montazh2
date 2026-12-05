import React from 'react';
import { Composition } from 'remotion';
import { Reel } from './Reel';
import { TOTAL } from './scenes';

export const RemotionRoot: React.FC = () => (
  <Composition id="Reel" component={Reel} durationInFrames={Math.ceil(TOTAL * 30)} fps={30} width={1080} height={1920} />
);
