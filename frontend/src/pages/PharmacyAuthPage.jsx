import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../api';
import PasswordField from '../components/PasswordField';
import { useAuth } from '../context/AuthContext';

export default function PharmacyAuthPage() {
  const { login, register, logout, loading } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState('login');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [form, setForm] = useState({
    phone_number: '',
    password: '',
    display_name: '',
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
    setSuccess('');
    try {
      if (mode === 'reset') {
        const { data } = await api.post('/auth/password-reset/', {
          phone_number: form.phone_number,
          ppb_premises_no: form.ppb_premises_no,
          new_password: form.password,
        });
        setSuccess(data.detail || 'Password reset successful. You may now sign in.');
        setMode('login');
        setForm({ ...form, password: '' });
        return;
      }

      const user = mode === 'login'
        ? await login(form.phone_number, form.password)
        : await register({ ...form, role: 'PHARMACY' });

      if (user.role !== 'PHARMACY') {
        logout();
        setError('This account is a Patient account. Please use the Patient Sign In page.');
        return;
      }
      navigate('/pharmacy');
    } catch (err) {
      const data = err.response?.data;
      const msg = data?.detail || (typeof data === 'object' ? Object.values(data).flat().join(' ') : null);
      setError(msg || 'Authentication failed. Please verify your pharmacy credentials.');
    }
  };

  return (
    <div className="row justify-content-center py-4">
      <div className="col-md-7 col-lg-5">
        <div className="card border-0 shadow-sm">
          <div className="card-body p-4">
            <div className="text-center mb-3">
              <span className="badge bg-primary-subtle text-primary mb-2 px-3 py-1">
                <i className="bi bi-shield-check me-1"></i>PPB-Licensed Pharmacies
              </span>
              <h5 className="fw-bold mb-1" style={{ color: '#19376d' }}>
                {mode === 'login'
                  ? 'Pharmacy Portal Sign In'
                  : mode === 'register'
                  ? 'Register Your Pharmacy'
                  : 'Reset Pharmacy Password'}
              </h5>
              <p className="text-muted small mb-0">
                Manage live inventory, review prescriptions, verify M-Pesa payments, and dispense orders.
              </p>
            </div>

            <div className="btn-group w-100 mb-3">
              <button
                type="button"
                className={`btn ${mode === 'login' ? 'btn-primary' : 'btn-outline-primary'}`}
                onClick={() => { setMode('login'); setError(''); setSuccess(''); }}
              >
                Sign In
              </button>
              <button
                type="button"
                className={`btn ${mode === 'register' ? 'btn-primary' : 'btn-outline-primary'}`}
                onClick={() => { setMode('register'); setError(''); setSuccess(''); }}
              >
                Onboard
              </button>
              <button
                type="button"
                className={`btn ${mode === 'reset' ? 'btn-primary' : 'btn-outline-primary'}`}
                onClick={() => { setMode('reset'); setError(''); setSuccess(''); }}
              >
                Reset
              </button>
            </div>

            {error && <div className="alert alert-danger py-2 small">{error}</div>}
            {success && <div className="alert alert-success py-2 small">{success}</div>}

            <form onSubmit={handleSubmit}>
              <div className="mb-2">
                <label className="form-label small fw-semibold">Registered Phone Number</label>
                <input
                  className="form-control"
                  placeholder="254722334455"
                  required
                  value={form.phone_number}
                  onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
                />
              </div>

              {mode === 'reset' && (
                <div className="mb-2">
                  <label className="form-label small fw-semibold">PPB Premises License No. (Verification)</label>
                  <input
                    className="form-control"
                    placeholder="e.g. PPB-PR-88210"
                    required
                    value={form.ppb_premises_no}
                    onChange={(e) => setForm({ ...form, ppb_premises_no: e.target.value })}
                  />
                </div>
              )}

              <PasswordField
                label={mode === 'reset' ? 'New Password' : 'Password'}
                value={form.password}
                onChange={(val) => setForm({ ...form, password: val })}
                showSuggestions={mode === 'register' || mode === 'reset'}
              />

              {mode === 'register' && (
                <div className="border rounded p-3 bg-light mb-3">
                  <div className="small fw-bold text-primary mb-2">
                    PPB Cap 244 &amp; Direct M-Pesa Details
                  </div>
                  <input
                    className="form-control form-control-sm mb-2"
                    placeholder="Pharmacy Name"
                    required
                    value={form.pharmacy_name}
                    onChange={(e) => setForm({ ...form, pharmacy_name: e.target.value })}
                  />
                  <input
                    className="form-control form-control-sm mb-2"
                    placeholder="Estate / Town (e.g. Roysambu)"
                    required
                    value={form.estate}
                    onChange={(e) => setForm({ ...form, estate: e.target.value })}
                  />
                  <input
                    className="form-control form-control-sm mb-2"
                    placeholder="PPB Premises License No."
                    required
                    value={form.ppb_premises_no}
                    onChange={(e) => setForm({ ...form, ppb_premises_no: e.target.value })}
                  />
                  <input
                    className="form-control form-control-sm mb-2"
                    placeholder="Superintendent Pharmacist Name"
                    required
                    value={form.superintendent_name}
                    onChange={(e) => setForm({ ...form, superintendent_name: e.target.value })}
                  />
                  <input
                    className="form-control form-control-sm mb-2"
                    placeholder="Superintendent PPB Practice No."
                    required
                    value={form.superintendent_ppb_no}
                    onChange={(e) => setForm({ ...form, superintendent_ppb_no: e.target.value })}
                  />
                  <div className="row g-2 mb-2">
                    <div className="col-5">
                      <select
                        className="form-select form-select-sm"
                        value={form.shortcode_type}
                        onChange={(e) => setForm({ ...form, shortcode_type: e.target.value })}
                      >
                        <option value="PAYBILL">Paybill</option>
                        <option value="TILL">Till</option>
                      </select>
                    </div>
                    <div className="col-7">
                      <input
                        className="form-control form-control-sm"
                        placeholder="M-Pesa Shortcode"
                        required
                        value={form.mpesa_shortcode}
                        onChange={(e) => setForm({ ...form, mpesa_shortcode: e.target.value })}
                      />
                    </div>
                  </div>
                  <div className="form-check">
                    <input
                      type="checkbox"
                      className="form-check-input"
                      id="indemnity"
                      checked={form.indemnity_signed}
                      onChange={(e) => setForm({ ...form, indemnity_signed: e.target.checked })}
                      required
                    />
                    <label className="form-check-label small" htmlFor="indemnity">
                      I attest all PPB licenses are active and accept Cap 244 Compliance &amp; Indemnity.
                    </label>
                  </div>
                </div>
              )}

              <button className="btn btn-primary w-100 py-2 fw-semibold" style={{ backgroundColor: '#19376d', borderColor: '#19376d' }} disabled={loading}>
                {loading
                  ? 'Please wait...'
                  : mode === 'login'
                  ? 'Access Pharmacy Portal'
                  : mode === 'register'
                  ? 'Submit Pharmacy Application'
                  : 'Update Password'}
              </button>
            </form>

            <div className="text-center border-top mt-4 pt-3 small text-muted">
              Looking for medicine as a patient?{' '}
              <Link to="/auth" className="fw-semibold text-decoration-none text-success">
                Patient Sign In
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
