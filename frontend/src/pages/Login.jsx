import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Sparkles, ArrowRight } from "lucide-react";
import { toast } from "sonner";
import Page from "../components/Page";
import Button from "../components/Button";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../services/api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const submit = async e => {
    e.preventDefault(); setBusy(true);
    try { await login(email, password); toast.success("Welcome back!"); navigate("/"); }
    catch (error) { toast.error(getErrorMessage(error)); }
    finally { setBusy(false); }
  };
  return <Page className="auth-page"><div className="auth-card card-surface"><div className="auth-mark"><Sparkles /></div><div className="eyebrow">GOOD TO SEE YOU AGAIN</div><h1>Welcome <span className="gradient-text">back.</span></h1><p>Your next craving is waiting.</p><form onSubmit={submit} className="auth-form"><label>Email address<input type="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" /></label><label>Password<input type="password" required value={password} onChange={e => setPassword(e.target.value)} placeholder="Your password" /></label><Button type="submit" block disabled={busy}>{busy ? "Signing in..." : "Sign in"} <ArrowRight size={16} /></Button></form><p className="auth-switch">New to Twiggy? <Link to="/signup">Create an account</Link></p></div></Page>;
}
