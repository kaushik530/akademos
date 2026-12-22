import { ReactNode, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { Bell, Search, Plus, Menu } from "lucide-react";
import Sidebar from "./Sidebar";

const MOBILE_QUERY = "(max-width: 768px)";
const SIDEBAR_MODE_KEY = "akademos:sidebar-mode:v1";

function isMobileViewport() {
  return typeof window !== "undefined" && window.matchMedia(MOBILE_QUERY).matches;
}

function readPinnedPreference(fallback: boolean): boolean {
  try {
    const stored = window.localStorage.getItem(SIDEBAR_MODE_KEY);
    return stored === null ? fallback : stored !== "auto-hide";
  } catch {
    return fallback;
  }
}

export default function AppShell({
  children,
  title,
  eyebrow,
  variant = "default",
  initialSidebarOpen = true,
}: {
  children: ReactNode;
  title?: string;
  eyebrow?: string;
  variant?: "default" | "workspace";
  initialSidebarOpen?: boolean;
}) {
  const [isMobile, setIsMobile] = useState<boolean>(() => isMobileViewport());
  const [sidebarPinned, setSidebarPinned] = useState<boolean>(() =>
    readPinnedPreference(initialSidebarOpen),
  );
  const [mobileOpen, setMobileOpen] = useState(false);
  const [hoverOpen, setHoverOpen] = useState(false);
  const mobileToggleRef = useRef<HTMLButtonElement>(null);
  const location = useLocation();
  const workspace = variant === "workspace";

  const sidebarOpen = isMobile
    ? mobileOpen
    : sidebarPinned || hoverOpen;

  useEffect(() => {
    const media = window.matchMedia(MOBILE_QUERY);
    const updateViewport = () => {
      const nextMobile = media.matches;
      setIsMobile(nextMobile);
      setMobileOpen(false);
      setHoverOpen(false);
    };
    media.addEventListener?.("change", updateViewport);
    window.addEventListener("resize", updateViewport);
    return () => {
      media.removeEventListener?.("change", updateViewport);
      window.removeEventListener("resize", updateViewport);
    };
  }, []);

  useEffect(() => {
    if (isMobile) setMobileOpen(false);
    else setHoverOpen(false);
  }, [location.pathname, isMobile]);

  useEffect(() => {
    try {
      window.localStorage.setItem(
        SIDEBAR_MODE_KEY,
        sidebarPinned ? "pinned" : "auto-hide",
      );
    } catch {
      // The preference is optional; navigation remains functional without storage.
    }
  }, [sidebarPinned]);

  useEffect(() => {
    if (!sidebarOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (isMobile) {
        setMobileOpen(false);
        mobileToggleRef.current?.focus();
      } else if (!sidebarPinned) {
        setHoverOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [sidebarOpen, isMobile, sidebarPinned]);

  const toggleSidebarMode = () => {
    const nextPinned = !sidebarPinned;
    setSidebarPinned(nextPinned);
    // When switching to auto-hide, leave it open beneath the pointer.
    setHoverOpen(!nextPinned);
  };

  const handleSidebarPointerEnter = () => {
    if (!isMobile && !sidebarPinned) setHoverOpen(true);
  };

  const handleSidebarPointerLeave = () => {
    if (!isMobile && !sidebarPinned) setHoverOpen(false);
  };

  const handleNavigate = () => {
    if (isMobile) setMobileOpen(false);
    else if (!sidebarPinned) setHoverOpen(false);
  };

  const shellClass = [
    "app-shell",
    sidebarOpen ? "sidebar-open" : "sidebar-closed",
    sidebarPinned ? "sidebar-pinned" : "sidebar-autohide",
    isMobile ? "app-shell--mobile" : "",
    workspace ? "app-shell--workspace" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={shellClass}>
      {!isMobile && !sidebarPinned && (
        <button
          type="button"
          className={`sidebar-edge-trigger${hoverOpen ? " is-inactive" : ""}`}
          aria-label="Reveal navigation menu"
          aria-controls="app-sidebar"
          aria-expanded={sidebarOpen}
          tabIndex={hoverOpen ? -1 : 0}
          onPointerEnter={handleSidebarPointerEnter}
          onPointerMove={handleSidebarPointerEnter}
          onFocus={handleSidebarPointerEnter}
          onClick={handleSidebarPointerEnter}
          onBlur={(event) => {
            const nextTarget = event.relatedTarget;
            const sidebar = document.getElementById("app-sidebar");
            if (!sidebar || !(nextTarget instanceof Node) || !sidebar.contains(nextTarget)) {
              setHoverOpen(false);
            }
          }}
        />
      )}

      <Sidebar
        id="app-sidebar"
        open={sidebarOpen}
        pinned={sidebarPinned}
        mobile={isMobile}
        onModeToggle={toggleSidebarMode}
        onMobileClose={() => setMobileOpen(false)}
        onNavigate={handleNavigate}
        onPointerEnter={handleSidebarPointerEnter}
        onPointerLeave={handleSidebarPointerLeave}
      />

      {isMobile && mobileOpen && (
        <button
          type="button"
          className="sidebar-backdrop"
          aria-label="Close navigation menu"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <main className="main">
        <header className="topbar">
          <div className="topbar-left">
            {isMobile && (
              <button
                ref={mobileToggleRef}
                type="button"
                className="icon-btn sidebar-toggle"
                aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
                aria-expanded={mobileOpen}
                aria-controls="app-sidebar"
                onClick={() => setMobileOpen((open) => !open)}
              >
                <Menu size={17} />
              </button>
            )}
            <div className="crumb">
              <span>AKADEMOS</span>
              {title && (
                <>
                  <i>/</i>
                  <b>{title}</b>
                </>
              )}
            </div>
          </div>
          <div className="top-actions">
            <button className="icon-btn" aria-label="Search">
              <Search size={17} />
            </button>
            <button className="icon-btn" aria-label="Notifications">
              <Bell size={17} />
              <span className="dot" />
            </button>
            <button className="new-btn">
              <Plus size={15} /> New plan
            </button>
          </div>
        </header>
        {workspace ? (
          <div className="page page--workspace">
            <div className="workspace-body">{children}</div>
          </div>
        ) : (
          <div className="page">
            <div className="page-head">
              {eyebrow && <span className="eyebrow">{eyebrow}</span>}
              {title && <h1>{title}</h1>}
            </div>
            {children}
          </div>
        )}
      </main>
    </div>
  );
}
