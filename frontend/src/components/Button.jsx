import { motion } from "framer-motion";

export default function Button({ children, className = "", variant = "primary", ...props }) {
  return (
    <motion.button
      whileHover={{ y: -2, scale: 1.015 }}
      whileTap={{ scale: 0.96 }}
      transition={{ type: "spring", stiffness: 420, damping: 18 }}
      className={`button button-${variant} ${className}`}
      {...props}
    >{children}<span className="button-shine" /></motion.button>
  );
}
