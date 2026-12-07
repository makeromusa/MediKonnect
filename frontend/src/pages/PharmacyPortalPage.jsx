import { useEffect, useState } from 'react';
import api from '../api';
import StatCard from '../components/StatCard';
import CountdownTimer from '../components/CountdownTimer';
import { useAuth } from '../context/AuthContext';

export default function PharmacyPortalPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [inventory, setInventory] = useState([]);
  const [reservations, setReservations] = useState([]);
  const [manualQueue, setManualQueue] = useState([]);
  const [pinMap, setPinMap] = useState({});
  const [etimsMap, setEtimsMap] = useState({});
  const [sightedMap, setSightedMap] = useState({});
  const [feedback, setFeedback] = useState('');
  const [unverified, setUnverified] = useState(false);
  const [showAddStock, setShowAddStock] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [customMode, setCustomMode] = useState(false);
  const [addError, setAddError] = useState('');
  const [catalog, setCatalog] = useState([]);
  const [newStock, setNewStock] = useState({
    medicine: '',
    molecule_name: '',
    brand_name: '',
    dosage_form: 'Tablet',
    strength: '',
    schedule_class: 'OTC',
    price_kes: '',
    available_quantity: 10,
  });

  const loadAll = async () => {
    api.get('/medicines/catalog/')
      .then((catRes) => setCatalog(catRes.data.results || catRes.data || []))
      .catch(() => {});

    try {
      const [stRes, invRes, resRes, manRes] = await Promise.all([
        api.get('/pharmacy/stats/'),
        api.get('/pharmacy/inventory/'),
        api.get('/reservations/'),
        api.get('/payments/manual-queue/'),
      ]);
      setUnverified(false);
      setStats(stRes.data);
      setInventory(invRes.data.results || invRes.data);
      setReservations(resRes.data.results || resRes.data);
      setManualQueue(manRes.data || []);
    } catch (err) {
      if (err.response?.status === 403) {
        setUnverified(true);
      } else {
        setFeedback('Could not load pharmacy operations data. Please refresh.');
      }
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const confirmAccurate = async (id) => {
    await api.post(`/pharmacy/inventory/${id}/confirm-accurate/`);
    setFeedback('Stock accuracy heartbeat updated.');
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

  const updateStockItem = async (e) => {
    e.preventDefault();
    if (!editItem) return;
    setFeedback('');
    try {
      await api.patch(`/pharmacy/inventory/${editItem.id}/`, {
        price_kes: editItem.price_kes,
        available_quantity: Number(editItem.available_quantity),
        is_available: Number(editItem.available_quantity) > 0,
      });
      setEditItem(null);
      setFeedback('Inventory item updated.');
      loadAll();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Could not update inventory item.');
    }
  };

  const deleteStockItem = async (inv) => {
    if (!window.confirm(`Remove ${inv.medicine_detail.molecule_name} from your inventory?`)) return;
    setFeedback('');
    try {
      await api.delete(`/pharmacy/inventory/${inv.id}/`);
      setFeedback('Medicine removed from inventory.');
      loadAll();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Cannot delete item with active reservations; mark OOS instead.');
    }
  };

  const reviewRx = async (id, decision) => {
    let rejection_reason = '';
    if (decision === 'REJECTED') {
      const input = window.prompt('Enter rejection reason for patient:', 'Prescription illegible or expired.');
      if (input === null) return;
      rejection_reason = input.trim() || 'Prescription invalid or illegible.';
    }
    await api.post(`/reservations/${id}/review-rx/`, { decision, rejection_reason });
    setFeedback(decision === 'APPROVED' ? 'Prescription approved. 12-minute stock lock started.' : 'Prescription rejected.');
    loadAll();
  };

  const verifyManual = async (txId, approved) => {
    await api.post(`/payments/${txId}/verify-manual/`, { approved });
    setFeedback(approved ? 'M-Pesa payment verified and Pickup PIN issued.' : 'M-Pesa TransID rejected.');
    loadAll();
  };

  const dispenseReservation = async (res) => {
    setFeedback('');
    try {
      await api.post(`/reservations/${res.id}/dispense/`, {
        pickup_pin: pinMap[res.id] || '',
        paper_rx_sighted: res.order_type === 'OTC' ? true : Boolean(sightedMap[res.id]),
        etims_receipt_no: etimsMap[res.id] || '',
      });
      setFeedback(`Order ${res.reference_code} dispensed successfully.`);
      loadAll();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Dispense failed. Check the 4-digit Pickup PIN.');
    }
  };

  const addStockItem = async (e) => {
    e.preventDefault();
    setFeedback('');
    setAddError('');
    try {
      const payload = customMode
        ? {
            molecule_name: newStock.molecule_name,
            brand_name: newStock.brand_name,
            dosage_form: newStock.dosage_form,
            strength: newStock.strength,
            schedule_class: newStock.schedule_class,
            price_kes: newStock.price_kes,
            available_quantity: Number(newStock.available_quantity),
            is_available: true,
          }
        : {
            medicine: Number(newStock.medicine),
            price_kes: newStock.price_kes,
            available_quantity: Number(newStock.available_quantity),
            is_available: true,
          };
      await api.post('/pharmacy/inventory/', payload);
      setShowAddStock(false);
      setCustomMode(false);
      setNewStock({
        medicine: '',
        molecule_name: '',
        brand_name: '',
        dosage_form: 'Tablet',
        strength: '',
        schedule_class: 'OTC',
        price_kes: '',
        available_quantity: 10,
      });
      setFeedback('Medicine added to pharmacy inventory.');
      loadAll();
    } catch (err) {
      const data = err.response?.data;
      const msg = data?.detail || (typeof data === 'object' ? Object.values(data).flat().join(' ') : null);
      setAddError(msg || 'Could not add medicine.');
    }
  };

  const statusBadge = (status) => {
    if (status === 'CONFIRMED' || status === 'DISPENSED') return 'bg-success';
    if (status === 'PENDING_PAYMENT') return 'bg-warning text-dark';
    if (status === 'EXPIRED' || status === 'CANCELLED' || status === 'RX_REJECTED') return 'bg-danger';
    return 'bg-info text-dark';
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <h4 className="fw-bold mb-1" style={{ color: '#19376d' }}>
            {stats?.pharmacy_name || user?.pharmacy_name || 'Pharmacy Operations Portal'}
          </h4>
          <div className="d-flex flex-wrap align-items-center gap-2 small text-muted">
            <span className="badge bg-primary-subtle text-primary">Pharmacy Operations Portal</span>
            {user?.pharmacy_ppb_no && <span>PPB: <strong>{user.pharmacy_ppb_no}</strong></span>}
            {user?.pharmacy_estate && <span>&middot; {user.pharmacy_estate}</span>}
            {user?.display_name && <span>&middot; Superintendent: <strong>{user.display_name}</strong></span>}
          </div>
        </div>
        <button className="btn btn-outline-secondary btn-sm" onClick={loadAll}>
          <i className="bi bi-arrow-clockwise me-1"></i>Refresh Queue
        </button>
      </div>

      {unverified && (
        <div className="alert alert-warning border-0 shadow-sm mb-4">
          <h6 className="fw-bold mb-1">
            <i className="bi bi-hourglass-split me-2"></i>Pending PPB License Verification
          </h6>
          <p className="small mb-0">
            Your pharmacy account has been registered and is awaiting human-in-the-loop verification by a MediKonnect PPB Administrator. Once your PPB premises license, superintendent pharmacist, and M-Pesa Paybill/Till are approved, your inventory and reservation queue will unlock here.
          </p>
        </div>
      )}

      {feedback && (
        <div className="alert alert-info alert-dismissible fade show small py-2" role="alert">
          {feedback}
          <button type="button" className="btn-close py-2" onClick={() => setFeedback('')}></button>
        </div>
      )}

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
          <div className="card-header bg-white fw-bold text-primary">Manual Paybill / Till TransID Review</div>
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

      {/* Reservations Queue */}
      <div className="card border-0 shadow-sm mb-4">
        <div className="card-header bg-white fw-bold">Reservations, Rx Review &amp; Counter Handover</div>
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
                  <td>
                    <span className={`badge ${statusBadge(r.status)}`}>{r.status.replace('_', ' ')}</span>
                  </td>
                  <td>
                    {r.status === 'PENDING_RX' && (
                      <div className="d-flex flex-wrap gap-1">
                        <button
                          className="btn btn-outline-primary btn-sm"
                          onClick={async () => {
                            try {
                              const { data } = await api.get(`/reservations/${r.id}/rx-url/`);
                              window.open(data.signed_url, '_blank', 'noopener,noreferrer');
                            } catch (err) {
                              setFeedback(err.response?.data?.detail || 'Could not load prescription image.');
                            }
                          }}
                        >
                          View Rx
                        </button>
                        <button className="btn btn-success btn-sm" onClick={() => reviewRx(r.id, 'APPROVED')}>Approve Rx</button>
                        <button className="btn btn-outline-danger btn-sm" onClick={() => reviewRx(r.id, 'REJECTED')}>Reject</button>
                      </div>
                    )}
                    {r.status === 'PENDING_PAYMENT' && (
                      <div className="d-flex align-items-center gap-2">
                        <span className="badge bg-warning-subtle text-dark border">SET ASIDE</span>
                        {r.expires_at && <CountdownTimer expiresAt={r.expires_at} onExpire={loadAll} />}
                      </div>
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
                            <input
                              type="checkbox"
                              className="form-check-input"
                              checked={Boolean(sightedMap[r.id])}
                              onChange={(e) => setSightedMap({ ...sightedMap, [r.id]: e.target.checked })}
                            />
                            <label className="form-check-label">Paper Rx Sighted</label>
                          </div>
                        )}
                        <button className="btn btn-success btn-sm" onClick={() => dispenseReservation(r)}>Dispense</button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
              {reservations.length === 0 && (
                <tr><td colSpan="5" className="text-center text-muted py-3">No reservations in queue.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Live Inventory & 1-Tap Heartbeat */}
      <div className="card border-0 shadow-sm">
        <div className="card-header bg-white d-flex justify-content-between align-items-center">
          <span className="fw-bold">Live Inventory &amp; Stock Heartbeat</span>
          <button className="btn btn-primary btn-sm" disabled={unverified} onClick={() => setShowAddStock(true)}>
            <i className="bi bi-plus-lg me-1"></i>Add Medicine
          </button>
        </div>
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
                  <td className="d-flex flex-wrap gap-1">
                    <button className="btn btn-outline-success btn-sm" onClick={() => confirmAccurate(inv.id)}>Confirm Accurate</button>
                    <button className="btn btn-outline-primary btn-sm" onClick={() => setEditItem({ ...inv })}>Edit</button>
                    <button className="btn btn-outline-secondary btn-sm" onClick={() => decrementWalkin(inv.id)}>-1 Walk-In</button>
                    <button className="btn btn-outline-warning btn-sm" onClick={() => toggleOos(inv.id)}>{inv.is_available ? 'Mark OOS' : 'Online'}</button>
                    <button className="btn btn-outline-danger btn-sm" onClick={() => deleteStockItem(inv)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {editItem && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <form className="modal-content border-0 shadow" onSubmit={updateStockItem}>
              <div className="modal-header">
                <h5 className="modal-title fw-bold">
                  Edit {editItem.medicine_detail.molecule_name} ({editItem.medicine_detail.brand_name})
                </h5>
                <button type="button" className="btn-close" onClick={() => setEditItem(null)}></button>
              </div>
              <div className="modal-body">
                <div className="row g-2">
                  <div className="col-6">
                    <label className="form-label small fw-semibold">Price (KES)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="1"
                      className="form-control"
                      required
                      value={editItem.price_kes}
                      onChange={(e) => setEditItem({ ...editItem, price_kes: e.target.value })}
                    />
                  </div>
                  <div className="col-6">
                    <label className="form-label small fw-semibold">Available Packs</label>
                    <input
                      type="number"
                      min="0"
                      className="form-control"
                      required
                      value={editItem.available_quantity}
                      onChange={(e) => setEditItem({ ...editItem, available_quantity: e.target.value })}
                    />
                  </div>
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-light" onClick={() => setEditItem(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save Changes</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showAddStock && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <form className="modal-content border-0 shadow" onSubmit={addStockItem}>
              <div className="modal-header">
                <h5 className="modal-title fw-bold">Add Medicine to Inventory</h5>
                <button type="button" className="btn-close" onClick={() => { setShowAddStock(false); setAddError(''); }}></button>
              </div>
              <div className="modal-body">
                {addError && <div className="alert alert-danger py-2 small">{addError}</div>}

                <div className="btn-group btn-group-sm w-100 mb-3">
                  <button
                    type="button"
                    className={`btn ${!customMode ? 'btn-primary' : 'btn-outline-primary'}`}
                    onClick={() => { setCustomMode(false); setAddError(''); }}
                  >
                    From PPB Catalog
                  </button>
                  <button
                    type="button"
                    className={`btn ${customMode ? 'btn-primary' : 'btn-outline-primary'}`}
                    onClick={() => { setCustomMode(true); setAddError(''); }}
                  >
                    Add New Medicine
                  </button>
                </div>

                {!customMode ? (
                  <div className="mb-3">
                    <label className="form-label small fw-semibold">Medicine (PPB Catalog)</label>
                    <select
                      className="form-select"
                      required
                      value={newStock.medicine}
                      onChange={(e) => setNewStock({ ...newStock, medicine: e.target.value })}
                    >
                      <option value="">Select medicine...</option>
                      {catalog
                        .filter((m) => !inventory.some((inv) => inv.medicine === m.id))
                        .map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.molecule_name} ({m.brand_name} {m.strength}, {m.schedule_class})
                          </option>
                        ))}
                    </select>
                  </div>
                ) : (
                  <div className="border rounded p-2 bg-light mb-3">
                    <div className="row g-2 mb-2">
                      <div className="col-6">
                        <label className="form-label small fw-semibold mb-1">Generic Molecule</label>
                        <input
                          className="form-control form-control-sm"
                          placeholder="e.g. Cetirizine"
                          required
                          value={newStock.molecule_name}
                          onChange={(e) => setNewStock({ ...newStock, molecule_name: e.target.value })}
                        />
                      </div>
                      <div className="col-6">
                        <label className="form-label small fw-semibold mb-1">Brand Name</label>
                        <input
                          className="form-control form-control-sm"
                          placeholder="e.g. Zyrtec"
                          value={newStock.brand_name}
                          onChange={(e) => setNewStock({ ...newStock, brand_name: e.target.value })}
                        />
                      </div>
                    </div>
                    <div className="row g-2 mb-2">
                      <div className="col-4">
                        <label className="form-label small fw-semibold mb-1">Form</label>
                        <input
                          className="form-control form-control-sm"
                          placeholder="Tablet"
                          value={newStock.dosage_form}
                          onChange={(e) => setNewStock({ ...newStock, dosage_form: e.target.value })}
                        />
                      </div>
                      <div className="col-4">
                        <label className="form-label small fw-semibold mb-1">Strength</label>
                        <input
                          className="form-control form-control-sm"
                          placeholder="10mg"
                          value={newStock.strength}
                          onChange={(e) => setNewStock({ ...newStock, strength: e.target.value })}
                        />
                      </div>
                      <div className="col-4">
                        <label className="form-label small fw-semibold mb-1">PPB Class</label>
                        <select
                          className="form-select form-select-sm"
                          value={newStock.schedule_class}
                          onChange={(e) => setNewStock({ ...newStock, schedule_class: e.target.value })}
                        >
                          <option value="OTC">OTC (Instant Lock)</option>
                          <option value="POM">POM (Rx Verify)</option>
                        </select>
                      </div>
                    </div>
                    <div className="form-text small">
                      Controlled narcotics are blocked. Prescription molecules (e.g. Amoxicillin, Metformin) are automatically enforced as POM requiring pharmacist Rx review.
                    </div>
                  </div>
                )}

                <div className="row g-2">
                  <div className="col-6">
                    <label className="form-label small fw-semibold">Price (KES)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="1"
                      className="form-control"
                      required
                      value={newStock.price_kes}
                      onChange={(e) => setNewStock({ ...newStock, price_kes: e.target.value })}
                    />
                  </div>
                  <div className="col-6">
                    <label className="form-label small fw-semibold">Available Packs</label>
                    <input
                      type="number"
                      min="1"
                      className="form-control"
                      required
                      value={newStock.available_quantity}
                      onChange={(e) => setNewStock({ ...newStock, available_quantity: e.target.value })}
                    />
                  </div>
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-light" onClick={() => { setShowAddStock(false); setAddError(''); }}>Cancel</button>
                <button type="submit" className="btn btn-success">Save to Stock</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
