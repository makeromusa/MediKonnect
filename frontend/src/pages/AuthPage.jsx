import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function AuthPage() {
  const { login, register, loading } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState('login');
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    phone_number: '',
    password: '',
    display_name: '',
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const user = mode === 'login'
        ? await login(form.phone_number, form.password)
        : await register({ ...form, role: 'PATIENT' });

      if (user.role === 'PHARMACY') {
        navigate('/pharmacy');
      } else {
        navigate('/');
      }
    } catch (err) {
      const data = err.response?.data;
      const msg = data?.detail || (typeof data === 'object' ? Object.values(data).flat().join(' ') : null);
      setError(msg || 'Authentication failed. Please check your credentials.');
    }
  };

  return (
    <div className="row justify-content-center py-4">
      <div className="col-md-6 col-lg-5">
        <div className="card border-0 shadow-sm">
          <div className="card-body p-4">
            <div className="text-center mb-3">
              <h5 className="fw-bold mb-1" style={{ color: '#19376d' }}>
                {mode === 'login' ? 'Patient Sign In' : 'Create Patient Account'}
              </h5>
              <p className="text-muted small mb-0">
                Search verified pharmacies, reserve medicines, and get your pickup PIN.
              </p>
            </div>

            <div className="btn-group w-100 mb-3">
              <button
                type="button"
                className={`btn ${mode === 'login' ? 'btn-primary' : 'btn-outline-primary'}`}
                onClick={() => { setMode('login'); setError(''); }}
              >
                Sign In
              </button>
              <button
                type="button"
                className={`btn ${mode === 'register' ? 'btn-primary' : 'btn-outline-primary'}`}
                onClick={() => { setMode('register'); setError(''); }}
              >
                Register
              </button>
            </div>

            {error && <div className="alert alert-danger py-2 small">{error}</div>}

            <form onSubmit={handleSubmit}>
              <div className="mb-3">
                <label className="form-label small fw-semibold">M-Pesa Phone Number</label>
                <input
                  className="form-control"
                  placeholder="0712345678 or 254712345678"
                  required
                  value={form.phone_number}
                  onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
                />
              </div>

              <div className="mb-3">
                <label className="form-label small fw-semibold">Password</label>
                <input
                  type="password"
                  className="form-control"
                  required
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>

              {mode === 'register' && (
                <div className="mb-3">
                  <label className="form-label small fw-semibold">Display Name or Initials</label>
                  <input
                    className="form-control"
                    placeholder="e.g. Wanjiku M."
                    value={form.display_name}
                    onChange={(e) => setForm({ ...form, display_name: e.target.value })}
                  />
                  <div className="form-text small">
                    Only your phone number and display name are collected (ODPC Data Protection Act 2019).
                  </div>
                </div>
              )}

              <button className="btn btn-success w-100 py-2 fw-semibold" disabled={loading}>
                {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            </form>

            <div className="text-center border-top mt-4 pt-3 small text-muted">
              Licensed community pharmacy?{' '}
              <Link to="/pharmacy/login" className="fw-semibold text-decoration-none" style={{ color: '#19376d' }}>
                Go to Pharmacy Portal
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
