
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Sparkles, ArrowRight, Check } from "lucide-react";
import { toast } from "sonner";

import Page from "../components/Page";
import Button from "../components/Button";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../services/api";

const allergensList = [
  "Peanuts",
  "Milk",
  "Soy",
  "Gluten",
  "Eggs",
  "Shellfish",
];

const fieldStyle = {
  width: "100%",
  boxSizing: "border-box",
  padding: "14px 16px",
  borderRadius: "12px",
  border: "1px solid rgba(255,255,255,0.12)",
  background: "#171717",
  color: "#ffffff",
  fontSize: "14px",
  outline: "none",
  transition: "border 0.2s ease",
};

const labelStyle = {
  display: "block",
  marginBottom: "9px",
  color: "#d4d4d4",
  fontSize: "13px",
  fontWeight: 500,
};

export default function Signup() {
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    city: "",
    address: "",
    diet: "veg",
    allergens: [],
    default_budget: 500,
  });

  const [busy, setBusy] = useState(false);

  const { signup, login } = useAuth();
  const navigate = useNavigate();

  const change = (e) => {
    const { name, value } = e.target;

    setForm((prev) => ({
      ...prev,
      [name]:
        name === "default_budget" ? Number(value) : value,
    }));
  };

  const toggleAllergen = (allergen) => {
    setForm((prev) => ({
      ...prev,
      allergens: prev.allergens.includes(allergen)
        ? prev.allergens.filter((item) => item !== allergen)
        : [...prev.allergens, allergen],
    }));
  };

  const submit = async (e) => {
    e.preventDefault();

    if (form.password.length < 8) {
      toast.error("Password must contain at least 8 characters.");
      return;
    }

    setBusy(true);

    try {
      const payload = {
        ...form,
        name: form.name.trim(),
        email: form.email.trim(),
        city: form.city.trim(),
        address: form.address.trim() || null,
      };

      await signup(payload);
      await login(form.email.trim(), form.password);

      toast.success("Your Twiggy account is ready!");
      navigate("/");
    } catch (error) {
      console.error("Signup error:", error.response?.data || error);
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Page className="auth-page">
      <div className="auth-card card-surface">

        <div className="auth-mark">
          <Sparkles />
        </div>

        <div className="eyebrow">
          JOIN THE DELICIOUS SIDE
        </div>

        <h1>
          Meet your <span className="gradient-text">Genie.</span>
        </h1>

        <p>Create your account and personalize your food journey.</p>

        <form
          onSubmit={submit}
          className="auth-form"
          style={{ gap: "20px" }}
        >

          <label>
            <span style={labelStyle}>Your name</span>
            <input
              style={fieldStyle}
              name="name"
              required
              minLength={2}
              maxLength={100}
              value={form.name}
              onChange={change}
              placeholder="Enter your full name"
            />
          </label>

          <label>
            <span style={labelStyle}>Email address</span>
            <input
              style={fieldStyle}
              name="email"
              type="email"
              required
              value={form.email}
              onChange={change}
              placeholder="you@example.com"
            />
          </label>

          <label>
            <span style={labelStyle}>Password</span>
            <input
              style={fieldStyle}
              name="password"
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={change}
              placeholder="At least 8 characters"
            />
          </label>

          <label>
            <span style={labelStyle}>City</span>
            <input
              style={fieldStyle}
              name="city"
              required
              minLength={2}
              value={form.city}
              onChange={change}
              placeholder="Your city"
            />
          </label>

          <label>
            <span style={labelStyle}>Delivery address</span>
            <input
              style={fieldStyle}
              name="address"
              value={form.address}
              onChange={change}
              placeholder="Your delivery address"
            />
          </label>

          {/* Food preference */}
          <label>
            <span style={labelStyle}>Your food preference</span>

            <select
              name="diet"
              value={form.diet}
              onChange={change}
              required
              style={{
                ...fieldStyle,
                appearance: "none",
                cursor: "pointer",
                border: "1px solid rgba(190,242,100,0.4)",
                backgroundColor: "#171717",
                color: "#bef264",
                fontWeight: 600,
              }}
            >
              <option value="veg">🥬 Vegetarian</option>
              <option value="jain">🌿 Jain</option>
              <option value="eggetarian">🥚 Eggetarian</option>
              <option value="nonveg">🍗 Non-vegetarian</option>
            </select>

            <small style={{
              display: "block",
              color: "#858585",
              marginTop: "8px",
              fontSize: "12px",
            }}>
              Your preference helps Genie personalize restaurant suggestions.
            </small>
          </label>

          {/* Allergens */}
          <div>
            <span style={labelStyle}>Food allergies</span>

            <div style={{
              display: "grid",
              gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
              gap: "10px",
            }}>
              {allergensList.map((allergen) => {
                const selected = form.allergens.includes(
                  allergen.toLowerCase()
                );

                return (
                  <button
                    key={allergen}
                    type="button"
                    onClick={() =>
                      toggleAllergen(allergen.toLowerCase())
                    }
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: "9px",
                      padding: "12px",
                      borderRadius: "11px",
                      border: selected
                        ? "1px solid #bef264"
                        : "1px solid rgba(255,255,255,0.1)",
                      background: selected
                        ? "rgba(190,242,100,0.10)"
                        : "#171717",
                      color: selected ? "#bef264" : "#b5b5b5",
                      cursor: "pointer",
                      fontSize: "13px",
                      textAlign: "left",
                    }}
                  >
                    <span style={{
                      width: "17px",
                      height: "17px",
                      borderRadius: "5px",
                      border: selected
                        ? "1px solid #bef264"
                        : "1px solid #666",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      flexShrink: 0,
                    }}>
                      {selected && <Check size={12} />}
                    </span>

                    {allergen}
                  </button>
                );
              })}
            </div>

            <small style={{
              display: "block",
              color: "#858585",
              marginTop: "9px",
              fontSize: "12px",
            }}>
              Select any allergies so Genie can respect your restrictions.
            </small>
          </div>

          {/* Budget */}
          <label>
            <span style={labelStyle}>Default food budget</span>

            <div style={{ position: "relative" }}>
              <span style={{
                position: "absolute",
                left: "16px",
                top: "50%",
                transform: "translateY(-50%)",
                color: "#bef264",
                fontWeight: 700,
              }}>
                ₹
              </span>

              <input
                style={{
                  ...fieldStyle,
                  paddingLeft: "38px",
                }}
                type="number"
                name="default_budget"
                min={1}
                required
                value={form.default_budget}
                onChange={change}
              />
            </div>
          </label>

          <Button type="submit" block disabled={busy}>
            {busy ? "Creating account..." : "Create account"}
            <ArrowRight size={16} />
          </Button>

        </form>

        <p className="auth-switch">
          Already a member? <Link to="/login">Sign in</Link>
        </p>

      </div>
    </Page>
  );
}
