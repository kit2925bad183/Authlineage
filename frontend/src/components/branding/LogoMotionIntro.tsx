import React, { useEffect, useState } from "react";
import { ChevronRight } from "lucide-react";

interface LogoMotionIntroProps {
  onComplete: () => void;
}

export const LogoMotionIntro: React.FC<LogoMotionIntroProps> = ({ onComplete }) => {
  const [stage, setStage] = useState<number>(0); // 0: init, 1: tracing, 2: wordmark, 3: tagline, 4: exit
  const [fadingOut, setFadingOut] = useState<boolean>(false);

  useEffect(() => {
    // Check if user prefers reduced motion
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReducedMotion) {
      sessionStorage.setItem("authlineage_intro_viewed", "true");
      onComplete();
      return;
    }

    // Sequence stages
    const t1 = setTimeout(() => setStage(1), 100);  // Trace shield & lines
    const t2 = setTimeout(() => setStage(2), 900);  // Reveal wordmark
    const t3 = setTimeout(() => setStage(3), 1600); // Reveal tagline
    const t4 = setTimeout(() => {
      setFadingOut(true);
      setTimeout(() => {
        sessionStorage.setItem("authlineage_intro_viewed", "true");
        onComplete();
      }, 500);
    }, 2800); // Smooth exit

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      clearTimeout(t4);
    };
  }, [onComplete]);

  const handleSkip = () => {
    setFadingOut(true);
    setTimeout(() => {
      sessionStorage.setItem("authlineage_intro_viewed", "true");
      onComplete();
    }, 200);
  };

  return (
    <div
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center bg-slate-950 transition-opacity duration-500 select-none ${
        fadingOut ? "opacity-0 pointer-events-none" : "opacity-100"
      }`}
    >
      {/* Background Ambient Glow */}
      <div className="absolute w-[500px] h-[500px] bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />

      {/* Main Logo Container */}
      <div className="relative z-10 flex flex-col items-center text-center px-4">
        {/* Animated Lineage Shield Mark */}
        <div className="w-24 h-24 mb-6 relative">
          <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
            <defs>
              <linearGradient id="intro-shield-bg" x1="24" y1="2" x2="24" y2="46" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stopColor="#1E293B" />
                <stop offset="100%" stopColor="#0F172A" />
              </linearGradient>
              <linearGradient id="intro-accent-flow" x1="12" y1="12" x2="36" y2="36" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stopColor="#38BDF8" />
                <stop offset="50%" stopColor="#3B82F6" />
                <stop offset="100%" stopColor="#10B981" />
              </linearGradient>
            </defs>

            {/* Shield Outline with stroke animation */}
            <path
              d="M24 3L41 10V24C41 34.5 33.5 42.5 24 45C14.5 42.5 7 34.5 7 24V10L24 3Z"
              fill="url(#intro-shield-bg)"
              stroke="#38BDF8"
              strokeWidth="1.5"
              strokeLinejoin="round"
              className={`transition-all duration-700 ${
                stage >= 1 ? "opacity-100 stroke-dashoffset-0" : "opacity-0"
              }`}
              style={{
                strokeDasharray: 140,
                strokeDashoffset: stage >= 1 ? 0 : 140,
                transition: "stroke-dashoffset 0.8s ease-out, opacity 0.4s ease-in",
              }}
            />

            {/* Monogram A-L Traversal Path */}
            <path
              d="M16 29L24 13L32 29"
              stroke="url(#intro-accent-flow)"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              style={{
                strokeDasharray: 45,
                strokeDashoffset: stage >= 1 ? 0 : 45,
                transition: "stroke-dashoffset 0.6s ease-out 0.2s",
              }}
            />

            <path
              d="M19 23H29"
              stroke="#38BDF8"
              strokeWidth="2"
              strokeLinecap="round"
              className={`transition-opacity duration-300 ${stage >= 1 ? "opacity-90" : "opacity-0"}`}
            />

            <path
              d="M24 13V35"
              stroke="#10B981"
              strokeWidth="2"
              strokeLinecap="round"
              strokeDasharray="2 3"
              className={`transition-opacity duration-500 ${stage >= 1 ? "opacity-100" : "opacity-0"}`}
            />

            {/* Identity Nodes Pulse */}
            <circle
              cx="24"
              cy="13"
              r="3.5"
              fill="#38BDF8"
              stroke="#FFFFFF"
              strokeWidth="1.5"
              className={`transition-all duration-300 ${stage >= 1 ? "scale-100 opacity-100" : "scale-0 opacity-0"}`}
            />
            <circle
              cx="16"
              cy="29"
              r="3"
              fill="#0F172A"
              stroke="#38BDF8"
              strokeWidth="2"
              className={`transition-all duration-300 delay-100 ${stage >= 1 ? "scale-100 opacity-100" : "scale-0 opacity-0"}`}
            />
            <circle
              cx="32"
              cy="29"
              r="3"
              fill="#0F172A"
              stroke="#10B981"
              strokeWidth="2"
              className={`transition-all duration-300 delay-200 ${stage >= 1 ? "scale-100 opacity-100" : "scale-0 opacity-0"}`}
            />

            {/* Checkmark */}
            <path
              d="M22 24L23.5 25.5L26.5 22.5"
              stroke="#FFFFFF"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              className={`transition-all duration-300 delay-300 ${stage >= 1 ? "opacity-100" : "opacity-0"}`}
            />
          </svg>
        </div>

        {/* Wordmark Reveal */}
        <div
          className={`transition-all duration-500 transform ${
            stage >= 2 ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          <div className="flex items-center justify-center gap-2">
            <h1 className="text-2xl md:text-3xl font-black tracking-wider text-white font-sans">
              AUTHLINEAGE
            </h1>
            <span className="text-[10px] font-bold tracking-widest uppercase px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
              v1.0-RC1
            </span>
          </div>
        </div>

        {/* Tagline Reveal */}
        <div
          className={`mt-2 transition-all duration-500 transform ${
            stage >= 3 ? "opacity-100 translate-y-0" : "opacity-0 translate-y-2"
          }`}
        >
          <p className="text-sm font-medium tracking-wide text-slate-400">
            Trace. Verify. Understand.
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Differential Authorization Regression Localization
          </p>
        </div>
      </div>

      {/* Skip Button */}
      <button
        onClick={handleSkip}
        className="absolute bottom-8 text-xs text-slate-400 hover:text-slate-200 flex items-center gap-1 transition-colors px-3 py-1.5 rounded-full bg-white/5 border border-white/10 hover:bg-white/10"
      >
        <span>Skip intro</span>
        <ChevronRight className="w-3.5 h-3.5" />
      </button>
    </div>
  );
};

export default LogoMotionIntro;
