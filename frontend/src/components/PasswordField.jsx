import { useState } from 'react';
import api from '../api';

function getStrength(pwd) {
  if (!pwd) return { label: '', color: '', pct: 0 };
  let score = 0;
  if (pwd.length >= 8) score++;
  if (/[A-Z]/.test(pwd)) score++;
  if (/[a-z]/.test(pwd)) score++;
  if (/[0-9]/.test(pwd)) score++;
  if (/[^A-Za-z0-9]/.test(pwd)) score++;
  if (score <= 2) return { label: 'Weak', color: 'danger', pct: 33 };
  if (score <= 4) return { label: 'Fair', color: 'warning', pct: 66 };
  return { label: 'Strong', color: 'success', pct: 100 };
}

export default function PasswordField({
  label = 'Password',
  value,
  onChange,
  showSuggestions = false,
  required = true,
}) {
  const [visible, setVisible] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const strength = showSuggestions ? getStrength(value) : null;

  const loadSuggestions = async () => {
    try {
      const { data } = await api.get('/auth/password-suggestions/');
      const list = data.suggestions || [];
      setSuggestions(list);
      if (list[0]) {
        onChange(list[0]);
        setVisible(true);
      }
    } catch {
      // ignore if offline
    }
  };

  return (
    <div className="mb-3">
      <div className="d-flex justify-content-between align-items-center mb-1">
        <label className="form-label small fw-semibold mb-0">{label}</label>
        {showSuggestions && (
          <button
            type="button"
            className="btn btn-link btn-sm p-0 text-decoration-none"
            onClick={loadSuggestions}
          >
            <i className="bi bi-magic me-1"></i>Suggest Strong Password
          </button>
        )}
      </div>

      <div className="input-group">
        <input
          type={visible ? 'text' : 'password'}
          className="form-control"
          required={required}
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
        <button
          type="button"
          className="btn btn-outline-secondary"
          onClick={() => setVisible(!visible)}
          aria-label={visible ? 'Hide password' : 'Show password'}
        >
          <i className={`bi ${visible ? 'bi-eye-slash' : 'bi-eye'}`}></i>
        </button>
      </div>

      {showSuggestions && value && (
        <div className="mt-1">
          <div className="progress" style={{ height: 4 }}>
            <div
              className={`progress-bar bg-${strength.color}`}
              style={{ width: `${strength.pct}%` }}
            ></div>
          </div>
          <div className={`small text-${strength.color} mt-1`}>
            Strength: {strength.label} (use 8+ chars, uppercase, number &amp; symbol)
          </div>
        </div>
      )}

      {showSuggestions && suggestions.length > 1 && (
        <div className="d-flex flex-wrap gap-1 mt-2">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              className="btn btn-outline-secondary btn-sm font-monospace"
              style={{ fontSize: '0.72rem' }}
              onClick={() => {
                onChange(s);
                setVisible(true);
              }}
            >
              {s}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
