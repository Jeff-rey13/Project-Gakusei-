"use client";

import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from "motion/react";
import { useEffect } from "react";

// Soft colour for the glass to blur. Each shape follows the pointer by a different amount,
// so the layers separate a little in depth. Motion values move them without re-rendering React.
const SHAPES = [
  { color: "var(--blob-navy)", depth: 14, className: "left-[-10%] top-[-15%] h-[38rem] w-[38rem]" },
  { color: "var(--blob-amber)", depth: 28, className: "right-[-8%] top-[20%] h-[30rem] w-[30rem]" },
  { color: "var(--blob-teal)", depth: 42, className: "bottom-[-20%] left-[30%] h-[34rem] w-[34rem]" },
];

function Shape({ x, y, color, depth, className }: (typeof SHAPES)[number] & { x: ReturnType<typeof useSpring>; y: ReturnType<typeof useSpring> }) {
  const tx = useTransform(x, (v) => v * depth);
  const ty = useTransform(y, (v) => v * depth);
  return (
    <motion.div
      style={{ x: tx, y: ty, background: color }}
      className={`absolute rounded-full blur-3xl will-change-transform ${className}`}
    />
  );
}

export function Backdrop() {
  const reduce = useReducedMotion();
  const px = useMotionValue(0);
  const py = useMotionValue(0);
  const x = useSpring(px, { stiffness: 40, damping: 20 });
  const y = useSpring(py, { stiffness: 40, damping: 20 });

  useEffect(() => {
    if (reduce) return;
    // Pointer position as -0.5..0.5 of the viewport.
    const move = (e: PointerEvent) => {
      px.set(e.clientX / window.innerWidth - 0.5);
      py.set(e.clientY / window.innerHeight - 0.5);
    };
    window.addEventListener("pointermove", move, { passive: true });
    return () => window.removeEventListener("pointermove", move);
  }, [reduce, px, py]);

  return (
    <div aria-hidden className="backdrop pointer-events-none fixed inset-0 z-0 overflow-hidden">
      {SHAPES.map((shape) => (
        <Shape key={shape.color} {...shape} x={x} y={y} />
      ))}
    </div>
  );
}
