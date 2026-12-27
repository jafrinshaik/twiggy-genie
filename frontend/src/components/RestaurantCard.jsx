import { motion } from "framer-motion";
import { ArrowUpRight, Clock3, Star } from "lucide-react";

const photos = [
  "photo-1517248135467-4c7edcad34c4",
  "photo-1555939594-58d7cb561ad1",
  "photo-1540189549336-e6e99c3679fe",
  "photo-1515003197210-e0cd7184f8b5",
  "photo-1565299624946-b28f40a0ae38",
  "photo-1547592180-85f173990554"
];

export function restaurantImage(item, index = 0) {
  if (item?.image_url || item?.image) return item.image_url || item.image;
  return `https://images.unsplash.com/${photos[index % photos.length]}?auto=format&fit=crop&w=900&q=85`;
}

export default function RestaurantCard({ restaurant, index = 0, onSelect }) {
  const name = restaurant.name || restaurant.restaurant_name || "Local favourite";
  return (
    <motion.article className="restaurant-card" initial={{ opacity: 0, y: 22 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: index * 0.055 }}>
      <button className="restaurant-image-wrap" onClick={() => onSelect?.(restaurant)} aria-label={`View ${name}`}>
        <img src={restaurantImage(restaurant, index)} alt={name} loading="lazy" />
        <span className="image-tag">CURATED FOR YOU</span>
        <span className="image-arrow"><ArrowUpRight size={18} /></span>
      </button>
      <div className="restaurant-info">
        <div><h3>{name}</h3><p>{restaurant.cuisine || restaurant.category || "Comfort food · Freshly made"}</p></div>
        <div className="rating"><Star size={14} fill="currentColor" /> {restaurant.rating ?? "4.5"}</div>
      </div>
      <div className="restaurant-meta"><span><Clock3 size={14} /> {restaurant.delivery_time || "25–35 min"}</span><span>{restaurant.is_open === false ? "Currently closed" : "Open now"}</span></div>
    </motion.article>
  );
}
