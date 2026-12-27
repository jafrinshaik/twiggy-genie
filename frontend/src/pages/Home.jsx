import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Search, Sparkles, Utensils, WandSparkles } from "lucide-react";
import { toast } from "sonner";
import Page from "../components/Page";
import Button from "../components/Button";
import RestaurantCard from "../components/RestaurantCard";
import { api, getErrorMessage } from "../services/api";

const fallbackRestaurants = [
  { restaurant_id: "R001", name: "Chaat Hub 1", cuisine: "South Indian", rating: 4.7 },
  { restaurant_id: "R031", name: "Biryani Express 31", cuisine: "Biryani · Indian", rating: 4.7 },
  { restaurant_id: "R073", name: "Tadka Cafe 73", cuisine: "Indian comfort food", rating: 4.5 },
  { restaurant_id: "R085", name: "Sweet Corner 85", cuisine: "Desserts · Bakery", rating: 4.6 },
];

function listFrom(data) {
  if (Array.isArray(data)) return data;
  return data?.restaurants || data?.items || data?.results || data?.data || [];
}

export default function Home() {
  const [restaurants, setRestaurants] = useState([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.restaurants().then(data => setRestaurants(listFrom(data))).catch(() => {
      setRestaurants(fallbackRestaurants);
      toast.message("Showing sample discovery cards", { description: "Connect the restaurant endpoint in src/services/api.js to load live data." });
    }).finally(() => setLoading(false));
  }, []);

  const filtered = restaurants.filter(r => (r.name || r.restaurant_name || "").toLowerCase().includes(query.toLowerCase()) || (r.cuisine || "").toLowerCase().includes(query.toLowerCase()));
  const selectRestaurant = (restaurant) => {
    navigate("/genie", { state: { prompt: `Show me the menu for ${restaurant.name || restaurant.restaurant_name}` } });
  };

  return <Page>
    <section className="hero">
      <div className="hero-copy">
        <div className="eyebrow"><span className="eyebrow-dot" /> YOUR PERSONAL FOOD COMPANION</div>
        <h1>Good food.<br /><span className="gradient-text">Great mood.</span><br />A little <em>genie</em> magic.</h1>
        <p>Cravings don't wait. Tell Twiggy what you're in the mood for and let the magic happen.</p>
        <div className="hero-actions">
          <Button onClick={() => navigate("/genie")}><Sparkles size={17} /> Chat with your Genie <ArrowRight size={16} /></Button>
          <Link to="/orders" className="text-link">Track an order <ArrowRight size={15} /></Link>
        </div>
        <div className="hero-proof"><div className="proof-avatars"><span>🍜</span><span>🥗</span><span>🍕</span></div><span><b>Made around your cravings</b><br />Discover something delicious today.</span></div>
      </div>
      <div className="hero-art">
        <div className="hero-orbit orbit-a" /><div className="hero-orbit orbit-b" />
        <div className="hero-glow" />
        <div className="hero-food"><img src="https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=1000&q=90" alt="Delicious pizza" /></div>
        <div className="floating-chip chip-one">✨ AI-picked for you</div>
        <div className="floating-chip chip-two">♡ Made with cravings</div>
        <div className="floating-spark spark-one">✦</div><div className="floating-spark spark-two">✧</div>
      </div>
    </section>

    <section className="section-block">
      <div className="section-heading"><div><div className="eyebrow">THE GOOD STUFF</div><h2>Find your next <span className="gradient-text">favourite.</span></h2></div><div className="search-box"><Search size={17} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search restaurants or cuisine" /></div></div>
      <div className="restaurant-grid">
        {loading ? Array.from({ length: 4 }).map((_, i) => <div className="skeleton-card" key={i} />) :
          filtered.map((restaurant, i) => <RestaurantCard key={restaurant.restaurant_id || restaurant.id || i} restaurant={restaurant} index={i} onSelect={selectRestaurant} />)}
      </div>
      {!loading && filtered.length === 0 && <div className="empty-state"><Utensils size={28} /><h3>No matches just yet</h3><p>Try another restaurant name or ask your Genie to find something.</p></div>}
    </section>

    <section className="genie-banner">
      <div className="banner-orb"><WandSparkles size={34} /></div>
      <div><div className="eyebrow">A SMARTER WAY TO ORDER</div><h2>Your cravings have a <span className="gradient-text">co-pilot.</span></h2><p>Ask for a cuisine, set a budget, mention your dietary needs — Twiggy gets the hint.</p></div>
      <Button onClick={() => navigate("/genie")}>Meet your Genie <ArrowRight size={16} /></Button>
    </section>
  </Page>;
}
