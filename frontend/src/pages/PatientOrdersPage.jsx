import { useEffect, useState } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';

export default function PatientOrdersPage() {
  const { user } = useAuth();
  const [reservations, setReservations] = useState([]);
  const [transMap, setTransMap] = useState({});
  const [reviewRes, setReviewRes] = useState(null);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');

  const loadReservations = async () => {
    const { data } = await api.get('/reservations/');
    setReservations(data.results || data);
  };

  useEffect(() => {
    loadReservations();
  }, []);

  const triggerStk = async (resId) => {
    const { data: tx } = await api.post('/payments/stk-push/', {
      reservation_id: resId,
      phone_number: user.phone_number,
    });
    if (window.confirm(`STK Push sent (${tx.checkout_request_id}). Click OK to simulate ResultCode 0 (Paid).`)) {
      await api.post('/payments/mpesa/callback/', {
        checkout_request_id: tx.checkout_request_id,
        result_code: 0,
      });
      loadReservations();
    }
  };

  const submitManualTrans = async (resId) => {
    const code = (transMap[resId] || '').trim();
    if (!code) return;
    try {
      await api.post('/payments/manual-transid/', {
        reservation_id: resId,
        mpesa_receipt_number: code,
      });
      loadReservations();
    } catch (err) {
      alert(err.response?.data?.detail || 'Invalid TransID.');
    }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    await api.post('/reviews/', { reservation: reviewRes.id, rating, comment });
    setReviewRes(null);
    setComment('');
    loadReservations();
  };

  return (
    <div>
      <h4 className="fw-bold mb-3" style={{ color: '#19376d' }}>My Reservations &amp; Pickup PINs</h4>
      <div className="d-flex flex-column gap-3">
        {reservations.map((r) => (
          <div className="card border-0 shadow-sm" key={r.id}>
            <div className="card-body">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <div>
                  <span className="fw-bold">{r.reference_code}</span> &middot; {r.pharmacy_name} ({r.pharmacy_estate})
                  <span className="badge bg-light text-dark border ms-2">{r.order_type}</span>
                </div>
                <span className={`badge ${r.status === 'CONFIRMED' || r.status === 'DISPENSED' ? 'bg-success' : 'bg-primary'}`}>
                  {r.status}
                </span>
              </div>

              <div className="small text-muted mb-2">
                {r.items.map((it) => `${it.medicine_name} x${it.quantity} (KES ${it.subtotal_kes})`).join(', ')}
              </div>

              {r.status === 'PENDING_PAYMENT' && r.expires_at && (
                <div className="alert alert-warning py-2 small mb-2">
                  <strong>12-Min Stock Lock Active</strong> until {new Date(r.expires_at).toLocaleTimeString()} · Paybill/Till {r.shortcode_type}: <strong>{r.mpesa_shortcode}</strong> (Ref: {r.reference_code})
                </div>
              )}

              {r.status === 'CONFIRMED' && r.pickup_pin_display && (
                <div className="alert alert-success py-2 small mb-2">
                  <strong>4-Digit Pickup PIN: <span className="fs-5">{r.pickup_pin_display}</span></strong> — Collect as soon as confirmed at <strong>{r.pharmacy_address}</strong>.
                  {r.order_type !== 'OTC' && ' Remember to bring your original paper prescription.'}
                </div>
              )}

              <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
                <span className="fw-bold">Total: KES {r.total_amount_kes}</span>
                {r.status === 'PENDING_PAYMENT' && (
                  <div className="d-flex flex-wrap gap-2">
                    <button className="btn btn-success btn-sm" onClick={() => triggerStk(r.id)}>
                      Pay via M-Pesa STK Push
                    </button>
                    <div className="input-group input-group-sm" style={{ width: 250 }}>
                      <input
                        className="form-control"
                        placeholder="Manual TransID"
                        value={transMap[r.id] || ''}
                        onChange={(e) => setTransMap({ ...transMap, [r.id]: e.target.value })}
                      />
                      <button className="btn btn-outline-primary" onClick={() => submitManualTrans(r.id)}>Submit</button>
                    </div>
                  </div>
                )}
                {r.status === 'DISPENSED' && !r.has_review && (
                  <button className="btn btn-outline-primary btn-sm" onClick={() => setReviewRes(r)}>
                    Leave Verified Review
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
        {reservations.length === 0 && <div className="text-muted">No reservations yet.</div>}
      </div>

      {reviewRes && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <form className="modal-content" onSubmit={submitReview}>
              <div className="modal-header">
                <h5 className="modal-title">Review {reviewRes.pharmacy_name}</h5>
                <button type="button" className="btn-close" onClick={() => setReviewRes(null)}></button>
              </div>
              <div className="modal-body">
                <label className="form-label small fw-semibold">Rating (1-5)</label>
                <select className="form-select mb-2" value={rating} onChange={(e) => setRating(Number(e.target.value))}>
                  {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} Stars</option>)}
                </select>
                <label className="form-label small fw-semibold">Comment</label>
                <textarea className="form-control" rows="3" value={comment} onChange={(e) => setComment(e.target.value)} />
              </div>
              <div className="modal-footer">
                <button type="submit" className="btn btn-success">Submit Review</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
