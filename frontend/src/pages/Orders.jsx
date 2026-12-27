import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClipboardList, PackageCheck, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import Page from "../components/Page";
import Button from "../components/Button";
import { api, getErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function Orders() {
  const { token } = useAuth();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(false);
  const load = async () => {
    if (!token) return;
    setLoading(true);
    try { const data = await api.orders(); setOrders(Array.isArray(data) ? data : data.orders || []); }
    catch (e) { toast.error(getErrorMessage(e)); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [token]);

  return <Page className="content-page">
    <div className="page-title-row"><div><div className="eyebrow">THE FOOD DIARY</div><h1>Your <span className="gradient-text">orders.</span></h1><p>Every delicious moment, all in one place.</p></div><div className="title-icon"><ClipboardList size={26} /></div></div>
    {!token ? <div className="empty-state large"><ClipboardList size={34} /><h2>Sign in to see your orders</h2><Link to="/login" className="button button-primary">Sign in</Link></div> :
      loading ? <div className="skeleton-card" /> : orders.length === 0 ? <div className="empty-state large"><div className="empty-emoji">🍱</div><h2>No orders yet.</h2><p>Your next favourite meal is one chat away.</p><Link to="/genie" className="button button-primary">Find food with Twiggy</Link></div> :
      <div className="orders-list">{orders.map(order => <article className="order-card card-surface" key={order.order_id || order.id}><div className="order-icon"><PackageCheck /></div><div className="order-main"><div className="order-title"><b>Order #{order.order_id || order.id}</b><span className={`status-pill ${(order.status || "").toLowerCase()}`}>{order.status}</span></div><p>{order.restaurant_name || "Restaurant"} · {order.items?.length || 0} item types</p><small>{order.created_at ? new Date(order.created_at).toLocaleString() : "Recent order"}</small></div><div className="order-price">₹{order.total_amount ?? order.subtotal ?? "—"}</div></article>)}</div>}
    <div className="refresh-row"><Button variant="ghost" onClick={load}><RefreshCw size={15} /> Refresh orders</Button></div>
  </Page>;
}
