import { useEffect, useState } from 'react';
import api from '../api';
import StatCard from '../components/StatCard';

export default function PharmacyPortalPage() {
  const [stats, setStats] = useState(null);
  const [inventory, setInventory] = useState([]);
  const [reservations, setReservations] = useState([]);
  const [manualQueue, setManualQueue] = useState([]);
  const [pinMap, setPinMap] = useState({});
  const [etimsMap, setEtimsMap] = useState({});
  const [sightedMap, setSightedMap] = useState({});

  const loadAll = async () => {
    const [stRes, invRes, resRes, manRes] = await Promise.all([
      api.get('/pharmacy/stats/'),
      api.get('/pharmacy/inventory/'),
      api.get('/reservations/'),
      api.get('/payments/manual-queue/'),
    ]);
    setStats(stRes.data);
    setInventory(invRes.data.results || invRes.data);
    setReservations(resRes.data.results || resRes.data);
    setManualQueue(manRes.data || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const confirmAccurate = async (id) => {
    await api.post(`/pharmacy/inventory/${id}/confirm-accurate/`);
    loadAll();
  };

  const decrementWalkin = async (id) => {
    await api.post(`/pharmacy/inventory/${id}/decrement-walkin/`);
    loadAll();
  };

  const toggleOos = async (id) => {
    await api.post(`/pharmacy/inventory/${id}/toggle-oos/`);
    loadAll();
  };

  const reviewRx = async (id, decision) => {
    await api.post(`/reservations/${id}/review-rx/`, { decision });
    loadAll();
  };

  const verifyManual = async (txId, approved) => {
    await api.post(`/payments/${txId}/verify-manual/`, { approved });
    loadAll();
  };

  const dispenseReservation = async (res) => {
    try {
      await api.post(`/reservations/${res.id}/dispense/`, {
        pickup_pin: pinMap[res.id] || '',
        paper_rx_sighted: res.order_type === 'OTC' ? true : Boolean(sightedMap[res.id]),
        etims_receipt_no: etimsMap[res.id] || '',
      });
      loadAll();
    } catch (err) {
      alert(err.response?.data?.detail || 'Dispense failed.');
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-3" style={{ color: '#19376d' }}>
        NiceAdmin Pharmacy Portal {stats?.pharmacy_name ? `— ${stats.pharmacy_name}` : ''}
      </h4>

      {stats && (
        <div className="row g-3 mb-4">
          <StatCard title="Pending Rx Review" value={stats.pending_rx_count} icon="bi-file-medical" color="warning" />
          <StatCard title="Set Aside (12m Locks)" value={stats.active_locks_count} icon="bi-lock" color="primary" />
          <StatCard title="Manual TransID Queue" value={stats.manual_review_count} icon="bi-phone" color="info" />
          <StatCard title="Low Stock (<=2)" value={stats.low_stock_count} icon="bi-exclamation-triangle" color="danger" />
        </div>
      )}

      {/* Manual M-Pesa TransID Verification Queue */}
      {manualQueue.length > 0 && (
        <div className="card border-0 shadow-sm mb-4">
          <div className="card-header bg-white fw-bold text-primary">Manual Paybill/Till TransID Review (Zero Escrow)</div>
          <div className="card-body table-responsive">
            <table className="table align-middle small mb-0">
              <thead>
                <tr><th>Ref</th><th>TransID</th><th>Phone</th><th>KES</th><th>Action</th></tr>
              </thead>
              <tbody>
                {manualQueue.map((tx) => (
                  <tr key={tx.id}>
                    <td className="fw-bold">{tx.reference_code}</td>
                    <td><code>{tx.mpesa_receipt_number}</code></td>
                    <td>{tx.phone_number}</td>
                    <td>{tx.amount_kes}</td>
                    <td className="d-flex gap-1">
                      <button className="btn btn-success btn-sm" onClick={() => verifyManual(tx.id, true)}>Verify Paid</button>
                      <button className="btn btn-outline-danger btn-sm" onClick={() => verifyManual(tx.id, false)}>Reject</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Reservations Queue: PENDING_RX, 12m Locks, CONFIRMED Pickup */}
      <div className="card border-0 shadow-sm mb-4">
        <div className="card-header bg-white fw-bold">Reservations, Rx Review &amp; 4-Digit Pickup PIN Handover</div>
        <div className="card-body table-responsive">
          <table className="table align-middle small mb-0">
            <thead>
              <tr><th>Ref</th><th>Patient</th><th>Items</th><th>Status</th><th>Counter Action</th></tr>
            </thead>
            <tbody>
              {reservations.map((r) => (
                <tr key={r.id}>
                  <td className="fw-bold">{r.reference_code} ({r.order_type})</td>
                  <td>{r.patient_name}</td>
                  <td>{r.items.map((i) => `${i.medicine_name} x${i.quantity}`).join(', ')}</td>
                  <td><span className="badge bg-info text-dark">{r.status}</span></td>
                  <td>
                    {r.status === 'PENDING_RX' && (
                      <div className="d-flex gap-1">
                        <button
                          className="btn btn-outline-primary btn-sm"
                          onClick={async () => {
                            try {
                              const { data } = await api.get(`/reservations/${r.id}/rx-url/`);
                              window.open(data.signed_url, '_blank', 'noopener,noreferrer');
                            } catch (err) {
                              alert(err.response?.data?.detail || 'Could not load Rx.');
                            }
                          }}
                        >
                          View Rx
                        </button>
                        <button className="btn btn-success btn-sm" onClick={() => reviewRx(r.id, 'APPROVED')}>Approve Rx (Start 12m Lock)</button>
                        <button className="btn btn-outline-danger btn-sm" onClick={() => reviewRx(r.id, 'REJECTED')}>Reject</button>
                      </div>
                    )}
                    {r.status === 'PENDING_PAYMENT' && (
                      <span className="badge bg-warning text-dark">SET ASIDE — RESERVED (12m Lock)</span>
                    )}
                    {r.status === 'CONFIRMED' && (
                      <div className="d-flex flex-wrap gap-1 align-items-center">
                        <input
                          className="form-control form-control-sm"
                          style={{ width: 95 }}
                          placeholder="4-digit PIN"
                          value={pinMap[r.id] || ''}
                          onChange={(e) => setPinMap({ ...pinMap, [r.id]: e.target.value })}
                        />
                        <input
                          className="form-control form-control-sm"
                          style={{ width: 115 }}
                          placeholder="KRA eTIMS Ref"
                          value={etimsMap[r.id] || ''}
                          onChange={(e) => setEtimsMap({ ...etimsMap, [r.id]: e.target.value })}
                        />
                        {r.order_type !== 'OTC' && (
                          <div className="form-check form-check-inline mb-0">
                            <input type="checkbox" className="form-check-input" checked={Boolean(sightedMap[r.id])} onChange={(e) => setSightedMap({ ...sightedMap, [r.id]: e.target.checked })} />
                            <label className="form-check-label">Paper Rx Sighted</label>
                          </div>
                        )}
                        <button className="btn btn-success btn-sm" onClick={() => dispenseReservation(r)}>Dispense</button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Inventory & 1-Tap Heartbeat */}
      <div className="card border-0 shadow-sm">
        <div className="card-header bg-white fw-bold">Live Inventory &amp; 1-Tap Stock Heartbeat</div>
        <div className="card-body table-responsive">
          <table className="table align-middle small mb-0">
            <thead>
              <tr><th>Medicine</th><th>Price (KES)</th><th>Available</th><th>Reserved</th><th>Status</th><th>Quick Actions</th></tr>
            </thead>
            <tbody>
              {inventory.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.medicine_detail.molecule_name} ({inv.medicine_detail.brand_name})</td>
                  <td>{inv.price_kes}</td>
                  <td>{inv.available_quantity}</td>
                  <td>{inv.reserved_quantity}</td>
                  <td>{inv.is_available ? <span className="badge bg-success">Online</span> : <span className="badge bg-danger">OOS</span>}</td>
                  <td className="d-flex gap-1">
                    <button className="btn btn-outline-success btn-sm" onClick={() => confirmAccurate(inv.id)}>Confirm Accurate</button>
                    <button className="btn btn-outline-secondary btn-sm" onClick={() => decrementWalkin(inv.id)}>-1 Walk-In</button>
                    <button className="btn btn-outline-danger btn-sm" onClick={() => toggleOos(inv.id)}>{inv.is_available ? 'Mark OOS' : 'Online'}</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
