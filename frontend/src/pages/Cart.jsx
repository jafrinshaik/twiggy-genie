import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ShoppingBag, ArrowRight, Minus, Plus, Sparkles } from "lucide-react";
import { toast } from "sonner";
import Page from "../components/Page";
import Button from "../components/Button";
import { api, getErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function Cart() {
  const { token } = useAuth();
  const [cart, setCart] = useState(null);
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState(null);

  const load = async () => {
    if (!token) return;
    setLoading(true);
    try { const data = await api.cart(); setCart(data.cart || data); }
    catch (e) { toast.error(getErrorMessage(e)); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [token]);

  const doPreview = async () => {
    try {
      const data = await api.previewOrder();
      setPreview(data);
      toast.success("Order preview ready");
    } catch (e) { toast.error(getErrorMessage(e)); }
  };

  const items = cart?.items || [];
  const subtotal = cart?.subtotal ?? items.reduce((sum, item) => sum + (item.total_price || item.unit_price * item.quantity), 0);

  return <Page className="content-page">
    <div className="page-title-row"><div><div className="eyebrow">YOUR GOODIES</div><h1>Your <span className="gradient-text">cart.</span></h1><p>All the delicious decisions, in one place.</p></div><div className="title-icon"><ShoppingBag size={26} /></div></div>
    {!token ? <div className="empty-state large"><ShoppingBag size={34} /><h2>Sign in to see your cart</h2><Link to="/login" className="button button-primary">Sign in <ArrowRight size={16} /></Link></div> :
      loading ? <div className="skeleton-card" /> : items.length === 0 ? <div className="empty-state large"><div className="empty-emoji">🛍️</div><h2>Your cart is taking a little break.</h2><p>Ask Twiggy to find something delicious for you.</p><Link to="/genie" className="button button-primary"><Sparkles size={17} /> Chat with Twiggy</Link></div> :
      <div className="cart-layout"><div className="cart-items card-surface">
        <div className="cart-section-head"><b>{items.length} delicious item{items.length > 1 ? "s" : ""}</b><span>{cart.restaurant_name}</span></div>
        {items.map(item => <div className="cart-item" key={item.dish_id}><div className="dish-thumb">🍽️</div><div className="cart-item-main"><b>{item.name || item.dish_name}</b><small>{item.veg_type || "Freshly prepared"}</small><span>₹{item.unit_price} each</span></div><div className="cart-item-total">₹{item.total_price || item.unit_price * item.quantity}<small>Qty {item.quantity}</small></div></div>)}
      </div><div className="summary-card card-surface"><div className="eyebrow">ORDER SUMMARY</div><h3>Almost yours.</h3><div className="summary-line"><span>Subtotal</span><b>₹{subtotal}</b></div><div className="summary-line"><span>Delivery & taxes</span><span>Calculated at checkout</span></div><div className="summary-total"><span>Total</span><b>₹{subtotal}</b></div><Button block onClick={doPreview}>Review order <ArrowRight size={16} /></Button>{preview && <div className="preview-note"><b>Preview created</b><p>{preview.message || "Review your order in the Genie chat and confirm before placing."}</p><Link to="/genie">Continue in chat ↗</Link></div>}<p className="secure-note">🔒 Your order is only placed after explicit confirmation.</p></div></div>}
  </Page>;
}
