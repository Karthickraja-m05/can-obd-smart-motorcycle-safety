import React from "react";

export const BackgroundEffects: React.FC = () => {
  return (
    <div className="ambient-backdrop" aria-hidden="true">
      {/* Dark Mode: Animated radial gradients & glowing particles */}
      <div className="ambient-layer dark-ambient">
        <span className="ambient-glow glow-cyan" />
        <span className="ambient-glow glow-purple" />
        <span className="ambient-glow glow-violet" />
        <span className="ambient-particle p-1" />
        <span className="ambient-particle p-2" />
        <span className="ambient-particle p-3" />
        <span className="ambient-particle p-4" />
        <span className="ambient-particle p-5" />
        <span className="ambient-particle p-6" />
        <span className="ambient-particle p-7" />
        <span className="ambient-particle p-8" />
      </div>

      {/* Light Mode: Soft gradient blobs, glass circles, floating highlights */}
      <div className="ambient-layer light-ambient">
        <span className="light-blob blob-1" />
        <span className="light-blob blob-2" />
        <span className="light-blob blob-3" />
        <span className="glass-circle circle-1" />
        <span className="glass-circle circle-2" />
        <span className="glass-circle circle-3" />
        <span className="light-highlight hl-1" />
        <span className="light-highlight hl-2" />
      </div>
    </div>
  );
};
