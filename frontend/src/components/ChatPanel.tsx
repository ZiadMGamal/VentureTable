import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import type { ChatMessage } from '../types';
import { Icon } from './Icons';
import type { IconName } from './Icons';

const SUGGESTIONS: { icon: IconName; text: string }[] = [
  { icon: 'target', text: 'Is this area good for my cuisine?' },
  { icon: 'users', text: 'How strong is the competition?' },
  { icon: 'flag', text: 'What are the main risks?' },
];

export default function ChatPanel({ ventureId }: { ventureId: number }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [messages]);

  async function send(text: string) {
    const q = text.trim();
    if (!q || busy) return;
    const history = messages;
    setMessages([...history, { role: 'user', content: q }, { role: 'assistant', content: '' }]);
    setInput('');
    setError('');
    setBusy(true);
    try {
      let acc = '';
      for await (const chunk of api.chat(ventureId, q, history)) {
        acc += chunk;
        setMessages((m) => [...m.slice(0, -1), { role: 'assistant', content: acc }]);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Chat failed');
      setMessages((m) => (m[m.length - 1]?.content === '' ? m.slice(0, -1) : m));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="chat">
      <div className="chat-head">
        <span className="avatar"><Icon name="spark" size={18} /></span>
        <div><b>AI advisor</b><small>Answers from your venture data and area analysis</small></div>
      </div>
      <div className="chat-log" aria-live="polite">
        {messages.length === 0 && (
          <div className="suggestions">
            <p className="muted">Try one of these, or ask your own question.</p>
            {SUGGESTIONS.map((s) => (
              <button key={s.text} className="sugg" onClick={() => send(s.text)}><Icon name={s.icon} size={18} /> {s.text}</button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.role === 'assistant' && <span className="avatar sm"><Icon name="spark" size={14} /></span>}
            <div className={`bubble ${m.role}`}>
              {m.content || (busy ? <span className="typing"><i /><i /><i /></span> : '')}
            </div>
          </div>
        ))}
        <div ref={bottom} />
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="composer">
        <input
          value={input}
          placeholder="Type your question"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.nativeEvent.isComposing) send(input);
          }}
        />
        <button className="send" aria-label="Send" onClick={() => send(input)} disabled={busy || !input.trim()}><Icon name="send" size={18} /></button>
      </div>
    </div>
  );
}
