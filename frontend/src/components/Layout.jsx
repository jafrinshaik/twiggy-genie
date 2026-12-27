import { Outlet, NavLink, Link, useLocation } from "react-router-dom";
import { motion } from "framer-motion";
import { Sparkles, ShoppingBag, ClipboardList, House, LogIn, LogOut, Menu, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../context/AuthContext";

const links = [
  { to: "/", label: "Discover", icon: House },
  { to: "/genie", label: "AI Genie", icon: Sparkles },
  { to: "/cart", label: "Your cart", icon: ShoppingBag },
  { to: "/orders", label: "Orders", icon: ClipboardList },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  return (
    <div className="app-shell">
      <div className="ambient ambient-one" /><div className="ambient ambient-two" />
      <header className="topbar">
        <Link to="/" className="brand" onClick={() => setOpen(false)}>
          <span className="brand-mark"><Sparkles size={19} /></span>
          <span>twiggy<span className="brand-light">genie</span><small>FOOD, WITH A LITTLE MAGIC</small></span>
        </Link>
        <button className="mobile-menu icon-button" onClick={() => setOpen(!open)} aria-label="Toggle navigation">{open ? <X /> : <Menu />}</button>
        <nav className={`nav-links ${open ? "nav-open" : ""}`}>
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} onClick={() => setOpen(false)} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
              <Icon size={16} /> {label}
            </NavLink>
          ))}
          {user ? (
            <button className="nav-auth" onClick={() => { logout(); setOpen(false); }}><LogOut size={16} /> Sign out</button>
          ) : (
            <Link className="nav-auth" to="/login" onClick={() => setOpen(false)}><LogIn size={16} /> Sign in</Link>
          )}
        </nav>
      </header>
      <main className="main-content" key={location.pathname}>
        <Outlet />
      </main>
      <footer className="footer"><span>© 2026 Twiggy Genie</span><span>Made with <b>✦</b> and a little appetite.</span></footer>
    </div>
  );
}
