import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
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
    role: 'PATIENT',
    pharmacy_name: '',
    estate: '',
    ppb_premises_no: '',
    superintendent_name: '',
    superintendent_ppb_no: '',
    mpesa_shortcode: '',
    shortcode_type: 'PAYBILL',
    indemnity_signed: false,
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const user = mode === 'login'
        ? await login(form.phone_number, form.password)
        : await register(form);
      if (user.role === 'PHARMACY') navigate('/pharmacy');
      else navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || JSON.stringify(err.response?.data) || 'Authentication failed.');
    }
  };

  const quickLogin = async (username, password) => {
    setError('');
    try {
      const user = await login(username, password);
      if (user.role === 'PHARMACY') navigate('/pharmacy');
      else navigate('/');
    } catch {
      setError('Demo login failed. Ensure Django backend is running on port 8000.');
    }
  };

  return (
    <div className="row justify-content-center py-3">
      <div className="col-md-6 col-lg-5">
        <div className="card border-0 shadow-sm">
          <div className="card-body p-4">
            <div className="btn-group w-100 mb-3">
              <button type="button" className={`btn ${mode === 'login' ? 'btn-primary' : 'btn-outline-primary'}`} onClick={() => setMode('login')}>
                Sign In
              </button>
              <button type="button" className={`btn ${mode === 'register' ? 'btn-primary' : 'btn-outline-primary'}`} onClick={() => setMode('register')}>
                Register
              </button>
            </div>

            {error && <div className="alert alert-danger py-2 small">{error}</div>}

            <form onSubmit={handleSubmit}>
              <div className="mb-2">
                <label className="form-label small fw-semibold">
                  {mode === 'login' ? 'Phone (e.g. 254712345678)' : 'M-Pesa Phone Number (07XX / 2547XX)'}
                </label>
                <input className="form-control" required value={form.phone_number} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} />
              </div>
              <div className="mb-2">
                <label className="form-label small fw-semibold">Password</label>
                <input type="password" className="form-control" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
              </div>

              {mode === 'register' && (
                <>
                  <div className="mb-2">
                    <label className="form-label small fw-semibold">Display Name / Initials (ODPC Minimal Info)</label>
                    <input className="form-control" placeholder="e.g. Kevin M." value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
                  </div>
                  <div className="mb-2">
                    <label className="form-label small fw-semibold">Account Type</label>
                    <select className="form-select" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                      <option value="PATIENT">Patient / Caregiver</option>
                      <option value="PHARMACY">PPB-Licensed Pharmacy</option>
                    </select>
                  </div>

                  {form.role === 'PHARMACY' && (
                    <div className="border rounded p-3 bg-light mb-2">
                      <div className="small fw-bold text-primary mb-2">PPB Cap 244 &amp; Direct M-Pesa Onboarding</div>
                      <input className="form-control form-control-sm mb-2" placeholder="Pharmacy Name" required value={form.pharmacy_name} onChange={(e) => setForm({ ...form, pharmacy_name: e.target.value })} />
                      <input className="form-control form-control-sm mb-2" placeholder="Estate / Town (e.g. Roysambu)" required value={form.estate} onChange={(e) => setForm({ ...form, estate: e.target.value })} />
                      <input className="form-control form-control-sm mb-2" placeholder="PPB Premises License No." required value={form.ppb_premises_no} onChange={(e) => setForm({ ...form, ppb_premises_no: e.target.value })} />
                      <input className="form-control form-control-sm mb-2" placeholder="Superintendent Pharmacist Name" required value={form.superintendent_name} onChange={(e) => setForm({ ...form, superintendent_name: e.target.value })} />
                      <input className="form-control form-control-sm mb-2" placeholder="Superintendent PPB Practice No." required value={form.superintendent_ppb_no} onChange={(e) => setForm({ ...form, superintendent_ppb_no: e.target.value })} />
                      <div className="row g-2 mb-2">
                        <div className="col-5">
                          <select className="form-select form-select-sm" value={form.shortcode_type} onChange={(e) => setForm({ ...form, shortcode_type: e.target.value })}>
                            <option value="PAYBILL">Paybill</option>
                            <option value="TILL">Till</option>
                          </select>
                        </div>
                        <div className="col-7">
                          <input className="form-control form-control-sm" placeholder="M-Pesa Shortcode" required value={form.mpesa_shortcode} onChange={(e) => setForm({ ...form, mpesa_shortcode: e.target.value })} />
                        </div>
                      </div>
                      <div className="form-check">
                        <input type="checkbox" className="form-check-input" id="indemnity" checked={form.indemnity_signed} onChange={(e) => setForm({ ...form, indemnity_signed: e.target.checked })} required />
                        <label className="form-check-label small" htmlFor="indemnity">
                          I attest all PPB licenses are active and accept Cap 244 Compliance &amp; Indemnity.
                        </label>
                      </div>
                    </div>
                  )}
                </>
              )}

              <button className="btn btn-success w-100 mt-2" disabled={loading}>
                {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            </form>

            <hr />
            <div className="small text-muted fw-semibold mb-2">Demo Day Quick Logins:</div>
            <div className="d-flex flex-wrap gap-2">
              <button className="btn btn-outline-secondary btn-sm" onClick={() => quickLogin('254712345678', 'patient123')}>
                Patient (Kevin)
              </button>
              <button className="btn btn-outline-secondary btn-sm" onClick={() => quickLogin('254722334455', 'pharmacy123')}>
                Pharmacy (Dr. Kamau)
              </button>
              <a href="http://127.0.0.1:8000/admin/" target="_blank" rel="noreferrer" className="btn btn-outline-primary btn-sm">
                Django Admin (UI 3)
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
