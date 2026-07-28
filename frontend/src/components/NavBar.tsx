import { useState, useEffect } from "react";

export default function NavBar() {
  const [isDark, setIsDark] = useState(() => {
    return localStorage.getItem("theme") === "dark";
  });

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add("dark");
      localStorage.setItem("theme", "dark");
    } else {
      root.classList.remove("dark");
      localStorage.setItem("theme", "light");
    }
  }, [isDark]);

  return (
    <header className="sticky top-0 z-40 w-full bg-white dark:bg-[#1e1e1e] border-b border-[#e0e0e0] dark:border-[#3a3a3a] shadow-xs transition-colors duration-200">
      <div className="max-w-[1920px] mx-auto px-6 py-3 flex items-center justify-between">
        <a href="/" className="flex items-center gap-3 text-decoration-none group">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#4285f4] to-[#a142f4] flex items-center justify-center text-white shadow-xs group-hover:scale-105 transition-transform">
            {/* Minimal 4-pointed Gemini star SVG */}
            <svg viewBox="0 0 24 24" fill="currentColor" className="w-4 h-4">
              <path d="M12 0L14.59 9.41L24 12L14.59 14.59L12 24L9.41 14.59L0 12L9.41 9.41L12 0Z" />
            </svg>
          </div>
          <h1 className="font-bold text-base tracking-tight text-[#202124] dark:text-[#e8eaed] m-0 leading-tight">
            Field Safety
          </h1>
        </a>

        <div className="flex items-center">
          {/* Simple Minimal Circular Light/Dark Theme Button */}
          <button
            onClick={() => setIsDark(!isDark)}
            title={isDark ? "Switch to Light Mode" : "Switch to Dark Mode"}
            className="w-9 h-9 rounded-full bg-[#f8f9fa] hover:bg-[#e0e0e0] dark:bg-[#2a2a2a] dark:hover:bg-[#3a3a3a] border border-[#e0e0e0] dark:border-[#3a3a3a] flex items-center justify-center text-[#202124] dark:text-[#e8eaed] transition-colors"
          >
            {isDark ? (
              /* Sun SVG for Dark Mode */
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4">
                <circle cx="12" cy="12" r="5" />
                <path d="M12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4" />
              </svg>
            ) : (
              /* Moon SVG for Light Mode */
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4">
                <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
              </svg>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
