import { motion } from "framer-motion";

export default function Page({ children, className = "" }) {
  return (
    <motion.section
      className={className}
      initial={{ opacity: 0, y: 18, filter: "blur(7px)" }}
      animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      exit={{ opacity: 0, y: -12, filter: "blur(5px)" }}
      transition={{ duration: 0.42, ease: [0.22, 1, 0.36, 1] }}
    >{children}</motion.section>
  );
}
