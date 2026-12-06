import { useEffect, useState } from 'react';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import CountdownTimer from '../components/CountdownTimer';

export default function PatientOrdersPage() {
  const { user } = useAuth();
  const [reservations, setReservations] = useState([]);
  const [transMap, setTransMap] = useState({});
  const [feedback, setFeedback] = useState('');
  const [payingReservationId, setPayingReservationId] = useState(null);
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
    setFeedback('');
    setPayingReservationId(resId);
    try {
      await api.post('/payments/stk-push/', {
        reservation_id: resId,
        phone_number: user.phone_number,
      });
      setFeedback('M-Pesa prompt sent. Complete it on your phone; the reservation will update after payment is confirmed.');
      loadReservations().catch(() => {
        setFeedback('M-Pesa prompt sent, but the reservation status could not be refreshed. Select Refresh to try again.');
      });
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Could not initiate M-Pesa STK Push.');
    } finally {
      setPayingReservationId(null);
    }
  };

  const submitManualTrans = async (resId) => {
    const code = (transMap[resId] || '').trim();
    if (!code) return;
    setFeedback('');
    try {
      await api.post('/payments/manual-transid/', {
        reservation_id: resId,
        mpesa_receipt_number: code,
      });
      setFeedback('Manual M-Pesa TransID submitted for pharmacist verification.');
      loadReservations();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Invalid TransID.');
    }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    await api.post('/reviews/', { reservation: reviewRes.id, rating, comment });
    setReviewRes(null);
    setComment('');
    loadReservations();
  };

  const statusBadge = (status) => {
    if (status === 'CONFIRMED' || status === 'DISPENSED') return 'bg-success';
    if (status === 'PENDING_PAYMENT') return 'bg-warning text-dark';
    if (status === 'EXPIRED' || status === 'CANCELLED' || status === 'RX_REJECTED') return 'bg-danger';
    return 'bg-primary';
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h4 className="fw-bold mb-0" style={{ color: '#19376d' }}>My Reservations &amp; Pickup PINs</h4>
        <button className="btn btn-outline-secondary btn-sm" onClick={loadReservations}>
          <i className="bi bi-arrow-clockwise me-1"></i>Refresh
        </button>
      </div>

      {feedback && (
        <div className="alert alert-info alert-dismissible fade show small py-2" role="alert">
          {feedback}
          <button type="button" className="btn-close py-2" onClick={() => setFeedback('')}></button>
        </div>
      )}

      <div className="d-flex flex-column gap-3">
        {reservations.map((r) => (
          <div className="card border-0 shadow-sm" key={r.id}>
            <div className="card-body">
              <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <div>
                  <span className="fw-bold">{r.reference_code}</span> &middot; {r.pharmacy_name} ({r.pharmacy_estate})
                  <span className="badge bg-light text-dark border ms-2">{r.order_type}</span>
                </div>
                <div className="d-flex align-items-center gap-2">
                  {r.status === 'PENDING_RX' && (
                <div className="alert alert-info py-2 small mb-2">
                  <strong>Awaiting Pharmacist Rx Review</strong> &middot; Your prescription is being verified by the pharmacy before payment unlocks.
                </div>
              )}

              {r.status === 'CANCELLED' && r.prescription?.rejection_reason && (
                <div className="alert alert-danger py-2 small mb-2">
                  <strong>Prescription Rejected:</strong> {r.prescription.rejection_reason}
                </div>
              )}

              {r.status === 'PENDING_PAYMENT' && r.expires_at && (
                    <CountdownTimer expiresAt={r.expires_at} onExpire={loadReservations} />
                  )}
                  <span className={`badge ${statusBadge(r.status)}`}>{r.status.replace('_', ' ')}</span>
                </div>
              </div>

              <div className="small text-muted mb-2">
                {r.items.map((it) => `${it.medicine_name} x${it.quantity} (KES ${it.subtotal_kes})`).join(', ')}
              </div>

              {r.status === 'PENDING_RX' && (
                <div className="alert alert-info py-2 small mb-2">
                  <strong>Awaiting Pharmacist Rx Review</strong> &middot; Your prescription is being verified by the pharmacy before payment unlocks.
                </div>
              )}

              {r.status === 'CANCELLED' && r.prescription?.rejection_reason && (
                <div className="alert alert-danger py-2 small mb-2">
                  <strong>Prescription Rejected:</strong> {r.prescription.rejection_reason}
                </div>
              )}

              {r.status === 'PENDING_PAYMENT' && r.expires_at && (
                <div className="alert alert-warning py-2 small mb-2">
                  <strong>12-Minute Stock Lock Active</strong> &middot; Paybill/Till {r.shortcode_type}: <strong>{r.mpesa_shortcode}</strong> (Account Ref: {r.reference_code})
                </div>
              )}

              {r.status === 'CONFIRMED' && r.pickup_pin_display && (
                <div className="alert alert-success py-2 small mb-2">
                  <strong>4-Digit Pickup PIN: <span className="fs-5 font-monospace">{r.pickup_pin_display}</span></strong> &middot; Ready for collection at <strong>{r.pharmacy_address}</strong>.
                  {r.order_type !== 'OTC' && ' Bring your original paper prescription.'}
                </div>
              )}

              {r.status === 'DISPENSED' && r.prescription?.etims_receipt_no && (
                <div className="small text-success mb-2">
                  <i className="bi bi-receipt me-1"></i>KRA eTIMS Receipt: <strong>{r.prescription.etims_receipt_no}</strong>
                </div>
              )}

              <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
                <span className="fw-bold">Total: KES {r.total_amount_kes}</span>
                {r.status === 'PENDING_PAYMENT' && (
                  <div className="d-flex flex-wrap gap-2">
                    <button
                      className="btn btn-success btn-sm"
                      onClick={() => triggerStk(r.id)}
                      disabled={payingReservationId === r.id}
                    >
                      {payingReservationId === r.id ? 'Requesting...' : 'Pay via M-Pesa STK Push'}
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
                <label className="form-label small fw-semibold">Rating (1 to 5)</label>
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
