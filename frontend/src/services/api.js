
import axios from "axios";

const baseURL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export const http = axios.create({
  baseURL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Attach JWT token automatically
http.interceptors.request.use((config) => {
  const token = localStorage.getItem("twiggy_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

// Handle API errors
http.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail =
      error.response?.data?.detail ||
      error.response?.data?.message;

    error.userMessage =
      detail ||
      error.message ||
      "Something went wrong. Please try again.";

    return Promise.reject(error);
  }
);

const unwrap = (response) => response.data;

export const api = {
  // Authentication
  login: async (email, password) =>
    unwrap(
      await http.post("/api/auth/login", {
        email,
        password,
      })
    ),

  signup: async (payload) =>
    unwrap(
      await http.post("/api/auth/signup", payload)
    ),

  // AI Chat
  chat: async (message, session_id) =>
    unwrap(
      await http.post("/api/chat", {
        message,
        ...(session_id ? { session_id } : {}),
      })
    ),

  // Chat Sessions
  sessions: async () =>
    unwrap(await http.get("/api/chat-sessions/")),

  session: async (id) =>
    unwrap(await http.get(`/api/chat-sessions/${id}`)),

  deleteSession: async (id) =>
    unwrap(await http.delete(`/api/chat-sessions/${id}`)),

  // Restaurants
  restaurants: async (params = {}) =>
    unwrap(
      await http.get("/api/restaurants/", { params })
    ),

  // Menus
  menu: async (restaurantId) =>
    unwrap(
      await http.get(
        `/api/menus/${encodeURIComponent(restaurantId)}`
      )
    ),

  // Cart
  cart: async () =>
    unwrap(await http.get("/api/cart/")),

  addToCart: async (dishId, quantity = 1) =>
    unwrap(
      await http.post("/api/cart/add", {
        dish_id: dishId,
        quantity,
      })
    ),

  // Orders
  previewOrder: async () =>
    unwrap(await http.post("/api/orders/preview")),

  placeOrder: async (confirmationId) =>
    unwrap(
      await http.post("/api/orders/confirm", {
        confirmation_id: confirmationId,
      })
    ),

  orders: async () =>
    unwrap(await http.get("/api/orders/")),

  trackOrder: async (orderId) =>
    unwrap(
      await http.get(`/api/orders/${orderId}`)
    ),

  cancelOrder: async (orderId) =>
    unwrap(
      await http.post(`/api/orders/${orderId}/cancel`)
    ),
};

// Reusable error message
export function getErrorMessage(error) {
  return (
    error?.userMessage ||
    error?.response?.data?.detail ||
    error?.message ||
    "Request failed."
  );
}
