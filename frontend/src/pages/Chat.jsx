
import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Bot,
  Send,
  Sparkles,
  Plus,
  MessageSquare,
  Trash2,
  UserRound
} from "lucide-react";
import { toast } from "sonner";

import Page from "../components/Page";
import Button from "../components/Button";
import { api, getErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";

const starters = [
  "Find vegetarian restaurants near me",
  "Show me something spicy under ₹300",
  "Find a high-rated biryani place",
  "Show my cart"
];

export default function Chat() {
  const { token } = useAuth();
  const location = useLocation();

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hey there! I'm Twiggy, your food genie. ✨ Tell me what you're craving and we'll make something delicious happen."
    }
  ]);

  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [busy, setBusy] = useState(false);
  const [deletingSessionId, setDeletingSessionId] = useState(null);

  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  useEffect(() => {
    if (location.state?.prompt) {
      setInput(location.state.prompt);
    }
  }, [location.state]);

  // Load saved chat sessions.
  useEffect(() => {
    if (!token) {
      setSessions([]);
      return;
    }

    let active = true;

    api.sessions()
      .then(data => {
        if (active) {
          setSessions(
            Array.isArray(data) ? data : data.sessions || []
          );
        }
      })
      .catch(() => {});

    return () => {
      active = false;
    };
  }, [token]);

  // Send a message to Twiggy.
  const send = async (text = input) => {
    const content = text.trim();

    if (!content || busy) return;

    if (!token) {
      toast.error("Please sign in to chat with Twiggy.");
      return;
    }

    setInput("");

    setMessages(prev => [
      ...prev,
      { role: "user", content }
    ]);

    setBusy(true);

    try {
      const result = await api.chat(content, sessionId);

      if (result.session_id) {
        setSessionId(result.session_id);
      }

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content:
            result.reply ||
            "I couldn't prepare a reply. Please try again."
        }
      ]);

      // Refresh saved sessions.
      const updatedSessions = await api.sessions();

      setSessions(
        Array.isArray(updatedSessions)
          ? updatedSessions
          : updatedSessions.sessions || []
      );

    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: `I couldn't reach the backend: ${getErrorMessage(error)}`
        }
      ]);
    } finally {
      setBusy(false);
    }
  };

  // Start a fresh conversation.
  const newChat = () => {
    setSessionId(null);

    setMessages([
      {
        role: "assistant",
        content:
          "A fresh chat, a fresh craving. What can I find for you? ✨"
      }
    ]);

    setInput("");
  };

  // Load an existing conversation.
  const loadSession = async (id) => {
    if (busy) return;

    try {
      const data = await api.session(id);
      const rows = data.messages || [];

      setSessionId(id);

      setMessages(
        rows.length
          ? rows.map(message => ({
              role: message.role,
              content: message.content
            }))
          : [
              {
                role: "assistant",
                content: "Welcome back! What are you craving?"
              }
            ]
      );

    } catch (error) {
      toast.error(getErrorMessage(error));
    }
  };

  // Delete a conversation without duplicate requests.
  const deleteSession = async (id) => {
    if (deletingSessionId !== null) return;

    setDeletingSessionId(id);

    try {
      await api.deleteSession(id);

      setSessions(prev =>
        prev.filter(session => session.id !== id)
      );

      if (sessionId === id) {
        newChat();
      }

      toast.success("Chat deleted");

    } catch (error) {
      toast.error(getErrorMessage(error));

    } finally {
      setDeletingSessionId(null);
    }
  };

  return (
    <Page className="chat-layout">

      <aside className="chat-sidebar">

        <Button
          className="new-chat-button"
          onClick={newChat}
        >
          <Plus size={17} />
          New conversation
        </Button>

        <div className="sidebar-label">
          YOUR RECENT CHATS
        </div>

        {sessions.map(session => (
          <div
            className={`history-row ${
              sessionId === session.id ? "selected" : ""
            }`}
            key={session.id}
          >
            <button
              onClick={() => loadSession(session.id)}
              disabled={busy}
            >
              <MessageSquare size={15} />
              <span>
                {session.title || "Food conversation"}
              </span>
            </button>

            <button
              className="delete-chat"
              onClick={() => deleteSession(session.id)}
              disabled={deletingSessionId !== null}
              aria-label="Delete chat"
              title="Delete chat"
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}

        {!token && (
          <p className="sidebar-note">
            Sign in to save your conversations.
          </p>
        )}

        <div className="sidebar-bottom">
          <span className="status-dot" />
          Genie is ready
        </div>

      </aside>

      <section className="chat-panel">

        <div className="chat-topline">

          <div className="genie-avatar">
            <Sparkles size={19} />
          </div>

          <div>
            <b>Twiggy Genie</b>
            <small>
              <span className="status-dot" />
              Your AI food companion
            </small>
          </div>

          <span className="chat-powered">
            POWERED BY AI
          </span>

        </div>

        <div className="messages-area">

          {messages.map((message, index) => (
            <motion.div
              key={index}
              initial={{
                opacity: 0,
                y: 12,
                scale: 0.98
              }}
              animate={{
                opacity: 1,
                y: 0,
                scale: 1
              }}
              className={`message-row ${
                message.role === "user"
                  ? "message-user"
                  : ""
              }`}
            >

              <div
                className={`message-avatar ${
                  message.role === "user"
                    ? "user-avatar"
                    : ""
                }`}
              >
                {message.role === "user"
                  ? <UserRound size={16} />
                  : <Bot size={17} />
                }
              </div>

              <div className="message-bubble">

                <span className="message-name">
                  {message.role === "user"
                    ? "YOU"
                    : "TWIGGY"
                  }
                </span>

                <p>{message.content}</p>

              </div>

            </motion.div>
          ))}

          {busy && (
            <div className="typing">
              <span />
              <span />
              <span />
              Twiggy is thinking
            </div>
          )}

          {messages.length < 3 && (
            <div className="starter-prompts">
              {starters.map(starter => (
                <button
                  key={starter}
                  onClick={() => send(starter)}
                  disabled={busy}
                >
                  {starter}
                  <span>↗</span>
                </button>
              ))}
            </div>
          )}

          <div ref={bottomRef} />

        </div>

        <form
          className="chat-composer"
          onSubmit={event => {
            event.preventDefault();
            send();
          }}
        >

          <input
            value={input}
            onChange={event => setInput(event.target.value)}
            placeholder="Tell Twiggy what you're craving..."
          />

          <Button
            type="submit"
            disabled={busy || !input.trim()}
          >
            <Send size={17} />
          </Button>

        </form>

        <p className="chat-disclaimer">
          Twiggy can make mistakes. Review your order before confirming.
        </p>

      </section>

    </Page>
  );
}
