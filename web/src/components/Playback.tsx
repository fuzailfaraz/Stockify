"use client";
import {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from "react";
import { MotionConfig } from "framer-motion";
import { Play, Pause } from "lucide-react";
const Playback = createContext({ running: true, toggle: () => {} });
export function usePlayback() {
  return useContext(Playback);
}
export function Player({ children }: { children: ReactNode }) {
  const [mounted, setMounted] = useState(false);
  const [running, set] = useState(false);
  useEffect(() => {
    setMounted(true);
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const reset = () =>
      set(!mq.matches && sessionStorage.getItem("stockify-pause") !== "yes");
    reset();
    mq.addEventListener("change", reset);
    return () => mq.removeEventListener("change", reset);
  }, []);
  function toggle() {
    sessionStorage.setItem("stockify-pause", running ? "yes" : "no");
    set(!running);
  }
  if (!mounted) return null;
  return (
    <Playback.Provider value={{ running, toggle }}>
      <MotionConfig reducedMotion={running ? "never" : "always"}>
        <div data-running={running}>{children}</div>
      </MotionConfig>
    </Playback.Provider>
  );
}
export function PlaybackButton() {
  const { running, toggle } = usePlayback(),
    label = running ? "Pause animation" : "Play animation";
  return (
    <button
      className="playback"
      type="button"
      onClick={toggle}
      aria-label={label}
      title={label}
    >
      {running ? (
        <Pause fill="currentColor" size={13} />
      ) : (
        <Play fill="currentColor" size={13} />
      )}
    </button>
  );
}
