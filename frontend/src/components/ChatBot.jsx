import { useState, useRef, useEffect } from 'react';
import { MessageCircle, X, Send, Loader } from 'lucide-react';
import toast from 'react-hot-toast';
import api from '../api';

export default function ChatBot({ scheduleId = null }) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const messagesEndRef = useRef(null);

  // Charger l'historique au montage
  useEffect(() => {
    if (isOpen && messages.length === 0) {
      loadHistory();
    }
  }, [isOpen]);

  // Scroll vers le bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadHistory = async () => {
    try {
      const res = await api.get('/chat/history');
      setMessages(
        res.data.map((m) => ({
          id: m.id,
          user: m.user_message,
          bot: m.bot_response,
          timestamp: new Date(m.created_at),
        }))
      );
    } catch (err) {
      console.log('Pas d\'historique yet');
    }
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMsg = input.trim();
    setInput('');
    setSuggestions([]);
    setLoading(true);

    try {
      const res = await api.post('/chat/message', {
        content: userMsg,
        schedule_id: scheduleId,
      });

      const newMessage = {
        id: Math.random(),
        user: userMsg,
        bot: res.data.message,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, newMessage]);
      setSuggestions(res.data.suggestions || []);
    } catch (err) {
      toast.error('Erreur envoi message');
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestion = (suggestion) => {
    setInput(suggestion);
  };

  return (
    <>
      {/* Floating button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="fixed bottom-6 right-6 z-40 w-14 h-14 rounded-full bg-gradient-to-br from-primary-500 to-primary-600 text-white shadow-lg hover:shadow-xl transition-all duration-200 hover:scale-110 flex items-center justify-center"
          title="Assistant d'étude"
        >
          <MessageCircle className="w-6 h-6" />
        </button>
      )}

      {/* Chat window */}
      {isOpen && (
        <div className="fixed bottom-6 right-6 z-50 w-96 max-w-[90vw] h-[600px] max-h-[80vh] bg-white rounded-2xl shadow-2xl border border-slate-200 flex flex-col overflow-hidden">
          {/* Header */}
          <div className="bg-gradient-to-r from-primary-500 to-primary-600 text-white px-6 py-4 flex items-center justify-between">
            <div>
              <h3 className="font-bold text-lg">Assistant d'étude</h3>
              <p className="text-xs opacity-90">Toujours là pour t'aider 🎓</p>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-2 hover:bg-primary-700 rounded-lg transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Messages area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gradient-to-b from-slate-50 to-white">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 space-y-2">
                <div className="text-4xl">👋</div>
                <p className="text-sm">Salut! Je suis ici pour t'aider</p>
                <p className="text-xs opacity-75">Pose-moi des questions sur:</p>
                <ul className="text-xs space-y-1">
                  <li>📅 Ton emploi du temps</li>
                  <li>📚 Générer des plans d'étude</li>
                  <li>🧠 Les sujets d'étude</li>
                </ul>
              </div>
            ) : (
              <>
                {messages.map((msg) => (
                  <div key={msg.id} className="space-y-2">
                    {/* User message */}
                    <div className="flex justify-end">
                      <div className="max-w-xs bg-gradient-to-r from-primary-400 to-primary-500 text-white px-4 py-2 rounded-2xl text-sm">
                        {msg.user}
                      </div>
                    </div>

                    {/* Bot message */}
                    <div className="flex justify-start">
                      <div className="max-w-xs bg-slate-200 text-slate-900 px-4 py-2 rounded-2xl text-sm whitespace-pre-wrap">
                        {msg.bot}
                      </div>
                    </div>
                  </div>
                ))}

                {loading && (
                  <div className="flex justify-start">
                    <div className="bg-slate-200 px-4 py-3 rounded-2xl flex items-center gap-2">
                      <Loader className="w-4 h-4 animate-spin" />
                      <span className="text-sm text-slate-600">En train de réfléchir...</span>
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          {/* Suggestions */}
          {suggestions.length > 0 && (
            <div className="px-4 py-2 bg-slate-50 border-t border-slate-200 flex flex-wrap gap-2">
              {suggestions.map((sug, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSuggestion(sug)}
                  className="text-xs px-3 py-1 rounded-full bg-white border border-slate-300 text-slate-700 hover:bg-slate-100 transition"
                >
                  {sug}
                </button>
              ))}
            </div>
          )}

          {/* Input area */}
          <form onSubmit={sendMessage} className="p-4 border-t border-slate-200 bg-white flex gap-2">
            <input
              type="text"
              placeholder="Votre question..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={loading}
              className="flex-1 px-4 py-2 rounded-full border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-primary-400 disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="p-2 rounded-full bg-primary-500 text-white hover:bg-primary-600 transition disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}
    </>
  );
}
