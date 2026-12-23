"use client";
import { usePlayback } from "./Playback";
import { ReactNode, useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { Maximize2, Minimize2, X } from "lucide-react";

export function IconButton({
  title,
  children,
  action,
}: {
  title: string;
  children: ReactNode;
  action: () => void;
}) {
  return (
    <button className="icon" title={title} aria-label={title} onClick={action}>
      {children}
    </button>
  );
}
export function Expandable({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  const [big, setBig] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!big) return;
    const node = panel.current!;
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") setBig(false);
    };
    const list: HTMLElement[] = [];
    for (
      let parent: HTMLElement | null = node;
      parent && parent !== document.body;
      parent = parent.parentElement
    ) {
      for (const el of Array.from(parent.parentElement!.children))
        if (el !== parent && el instanceof HTMLElement && !el.inert) {
          el.inert = true;
          list.push(el);
        }
    }
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", escape);
    return () => {
      document.body.style.overflow = "";
      window.removeEventListener("keydown", escape);
      list.forEach((e) => (e.inert = false));
    };
  }, [big]);
  return (
    <div className={"expandHost " + className}>
      <div ref={panel} className={"expandInner " + (big ? "big" : "")}>
        <div className="expand">
          <IconButton
            title={big ? "Restore view" : "Expand view"}
            action={() => setBig(!big)}
          >
            {big ? <Minimize2 /> : <Maximize2 />}
          </IconButton>
        </div>
        {children}
      </div>
    </div>
  );
}
export function Sheet({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        close();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      dialog.close();
    };
  }, [close]);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div>
        <div className="flex items-center justify-between mb-5">
          <h2>{title}</h2>
          <IconButton title="Close" action={close}>
            <X />
          </IconButton>
        </div>
        {children}
      </div>
    </dialog>
  );
}
export function Reveal({ id, children }: { id: string; children: ReactNode }) {
  const { running } = usePlayback();
  return (
    <motion.section
      id={id}
      initial={false}
      onViewportEnter={(entry) => entry?.target.classList.add("entered")}
      onViewportLeave={(entry) => entry?.target.classList.remove("entered")}
      viewport={{ margin: "0px 0px -2% 0px" }}
      data-animate={running}
    >
      {children}
    </motion.section>
  );
}
export function Tabs({
  items,
  current,
  change,
}: {
  items: string[];
  current: string;
  change: (s: string) => void;
}) {
  return (
    <div className="tabs">
      {items.map((item) => (
        <button
          key={item}
          aria-pressed={item === current}
          onClick={() => change(item)}
        >
          {item}
        </button>
      ))}
    </div>
  );
}
