import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, Marker, Popup, TileLayer } from 'react-leaflet';
import L from 'leaflet';
import api from '../api';
import { useAuth } from '../context/AuthContext';

// Fix default Leaflet marker icon paths in Vite
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

export default function MedicineSearchPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [estate, setEstate] = useState('');
  const [openOnly, setOpenOnly] = useState(true);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);

  // Trust drawer & Checkout modal
  const [trustPharmacy, setTrustPharmacy] = useState(null);
  const [selectedItem, setSelectedItem] = useState(null);
  const [qty, setQty] = useState(1);
  const [rxFile, setRxFile] = useState(null);
  const [dpaConsent, setDpaConsent] = useState(false);
  const [mpesaPhone, setMpesaPhone] = useState('');
  const [checkoutMsg, setCheckoutMsg] = useState('');
  const [activeRes, setActiveRes] = useState(null);
  const [activeTx, setActiveTx] = useState(null);
  const [manualTransId, setManualTransId] = useState('');

  useEffect(() => {
    if (query.trim().length < 3) {
      setResults([]);
      return;
    }
    const timer = setTimeout(() => fetchMedicines(), 300);
    return () => clearTimeout(timer);
  }, [query, estate, openOnly]);

  const fetchMedicines = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/medicines/search/', {
        params: { q: query.trim(), estate, open_now: openOnly },
      });
      setResults(data.results || []);
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handleReserve = async (e) => {
    e.preventDefault();
    if (!user) return navigate('/auth');
    setCheckoutMsg('');
    try {
      const formData = new FormData();
      formData.append('pharmacy_id', selectedItem.pharmacy.id);
      formData.append('items', JSON.stringify([{ inventory_item_id: selectedItem.id, quantity: qty }]));
      if (selectedItem.medicine.requires_prescription) {
        if (!rxFile || !dpaConsent) {
          setCheckoutMsg('Prescription photo and ODPC DPA 2019 consent are required for POM.');
          return;
        }
        formData.append('prescription_image', rxFile);
        formData.append('dpa_consent', 'true');
      }

      const { data: res } = await api.post('/reservations/', formData);
      setActiveRes(res);

      if (res.status === 'PENDING_RX') {
        setCheckoutMsg(`Reservation ${res.reference_code} submitted for Pharmacist Rx Review (<=15m SLA).`);
        return;
      }

      const { data: tx } = await api.post('/payments/stk-push/', {
        reservation_id: res.id,
        phone_number: mpesaPhone || user.phone_number,
      });
      setActiveTx(tx);
      setCheckoutMsg(`STK Push sent for ${res.reference_code}. Check your phone or use Paybill/Till fallback below.`);
    } catch (err) {
      setCheckoutMsg(err.response?.data?.detail || 'Reservation failed.');
    }
  };

  const submitManualTransId = async () => {
    if (!activeRes || !manualTransId.trim()) return;
    try {
      await api.post('/payments/manual-transid/', {
        reservation_id: activeRes.id,
        mpesa_receipt_number: manualTransId.trim(),
      });
      setCheckoutMsg('Manual TransID submitted for Pharmacist verification (MANUAL_REVIEW).');
      setTimeout(() => navigate('/orders'), 1200);
    } catch (err) {
      setCheckoutMsg(err.response?.data?.detail || 'Could not submit TransID.');
    }
  };

  const simulateCallback = async (code) => {
    if (!activeTx) return;
    await api.post('/payments/mpesa/callback/', {
      checkout_request_id: activeTx.checkout_request_id,
      result_code: code,
    });
    if (code === 0) {
      setSelectedItem(null);
      navigate('/orders');
    } else {
      setCheckoutMsg(`STK ResultCode ${code} — you may retry or submit Paybill TransID below.`);
    }
  };

  return (
    <div>
      {/* Medilab-inspired Hero Search (Pull-Only, Zero Recommendations, Zero POM Ads) */}
      <div className="mk-hero rounded-3 p-4 mb-4 shadow-sm">
        <h3 className="fw-bold mb-1">Find Verified Community Pharmacy Stock</h3>
        <p className="mb-3 opacity-75 small">
          Search strictly by medicine or generic molecule name (min 3 characters). PPB-verified pharmacies only · Zero escrow.
        </p>
        <div className="row g-2 align-items-center">
          <div className="col-md-6">
            <input
              className="form-control form-control-lg"
              placeholder="Search medicine or molecule (e.g. Paracetamol, Amoxicillin, Metformin)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <select className="form-select form-select-lg" value={estate} onChange={(e) => setEstate(e.target.value)}>
              <option value="">All Towns / Estates</option>
              <option value="Roysambu">Roysambu</option>
              <option value="Kasarani">Kasarani</option>
              <option value="Kiambu">Kiambu</option>
            </select>
          </div>
          <div className="col-md-3 d-flex align-items-center gap-2">
            <div className="form-check form-switch text-white">
              <input className="form-check-input" type="checkbox" id="openNow" checked={openOnly} onChange={(e) => setOpenOnly(e.target.checked)} />
              <label className="form-check-label fw-semibold" htmlFor="openNow">Open Now Only</label>
            </div>
          </div>
        </div>
      </div>

      {/* Interactive Leaflet + OpenStreetMap */}
      {results.length > 0 && (
        <div className="card border-0 shadow-sm mb-4">
          <div className="card-body p-2">
            <MapContainer center={[-1.2185, 36.8892]} zoom={12} scrollWheelZoom={false}>
              <TileLayer
                attribution="&copy; OpenStreetMap contributors"
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {results.map((item) => (
                <Marker key={item.id} position={[Number(item.pharmacy.latitude), Number(item.pharmacy.longitude)]}>
                  <Popup>
                    <strong>{item.pharmacy.name}</strong><br />
                    {item.medicine.molecule_name} &middot; KES {item.price_kes}<br />
                    <small>{item.freshness_label}</small>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        </div>
      )}

      {/* Search Results (Neutral, Factual Cards) */}
      {query.trim().length < 3 ? (
        <div className="card border-0 shadow-sm p-4 text-center text-muted">
          <i className="bi bi-search fs-2 text-primary mb-2"></i>
          <div className="fw-semibold">Enter at least 3 characters above to search verified pharmacy stock.</div>
          <small>MediKonnect never displays unsolicited POM promotions or automated drug recommendations.</small>
        </div>
      ) : loading ? (
        <div className="text-center py-5 text-muted">Searching PPB-verified pharmacies...</div>
      ) : (
        <div className="row g-3">
          {results.map((item) => (
            <div className="col-md-6 col-lg-4" key={item.id}>
              <div className="card border-0 shadow-sm h-100">
                <div className="card-body d-flex flex-column">
                  <div className="d-flex justify-content-between align-items-start mb-2">
                    <div>
                      <h5 className="fw-bold mb-0">{item.medicine.molecule_name}</h5>
                      <small className="text-muted">
                        {item.medicine.brand_name} &middot; {item.medicine.strength} &middot; {item.medicine.dosage_form}
                      </small>
                    </div>
                    <span className={`badge ${item.medicine.requires_prescription ? 'bg-secondary' : 'bg-info-subtle text-info'}`}>
                      {item.medicine.schedule_class}
                    </span>
                  </div>

                  <div className="bg-light rounded p-2 mb-3 small">
                    <div className="d-flex align-items-center justify-content-between">
                      <span className="fw-semibold text-primary">
                        <i className="bi bi-patch-check-fill text-success me-1"></i>
                        {item.pharmacy.name}
                      </span>
                      <button className="btn btn-link btn-sm p-0 text-decoration-none" onClick={() => setTrustPharmacy(item.pharmacy)}>
                        PPB Info
                      </button>
                    </div>
                    <div className="text-muted">
                      {item.pharmacy.estate} &middot;{' '}
                      <span className={item.pharmacy.is_open_now ? 'text-success fw-semibold' : 'text-danger fw-semibold'}>
                        {item.pharmacy.is_open_now ? 'Open Now' : 'Closed'}
                      </span>
                    </div>
                    <span className={`badge bg-${item.freshness_color}-subtle text-${item.freshness_color} mt-1`}>
                      <i className="bi bi-clock me-1"></i>{item.freshness_label}
                    </span>
                  </div>

                  <div className="d-flex justify-content-between align-items-center mt-auto">
                    <div>
                      <div className="fs-4 fw-bold text-success">KES {item.price_kes}</div>
                      <small className="text-muted">
                        {item.stock_badge.replace('_', ' ')} ({item.available_quantity})
                      </small>
                    </div>
                    <button
                      className="btn btn-primary btn-sm px-3"
                      disabled={!item.pharmacy.is_open_now || item.available_quantity === 0}
                      onClick={() => {
                        if (!user) return navigate('/auth');
                        setSelectedItem(item);
                        setActiveRes(null);
                        setActiveTx(null);
                        setCheckoutMsg('');
                      }}
                    >
                      Reserve Pickup
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
          {results.length === 0 && (
            <div className="col-12 text-center py-4 text-muted">No verified open pharmacies matched "{query}".</div>
          )}
        </div>
      )}

      {/* PPB Trust Modal */}
      {trustPharmacy && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fw-bold">PPB License Verification</h5>
                <button className="btn-close" onClick={() => setTrustPharmacy(null)}></button>
              </div>
              <div className="modal-body small">
                <p><strong>Pharmacy:</strong> {trustPharmacy.name}</p>
                <p><strong>PPB Premises No:</strong> {trustPharmacy.ppb_premises_no}</p>
                <p><strong>Superintendent:</strong> {trustPharmacy.superintendent_name}</p>
                <p><strong>Expiry Date:</strong> {trustPharmacy.ppb_expiry_date || '2026-12-31'}</p>
                <p className="text-muted mb-0">Documentary PPB verification completed by MediKonnect Platform Admin.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Single-Pharmacy Checkout Modal */}
      {selectedItem && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fw-bold">
                  Reserve {selectedItem.medicine.molecule_name} &middot; {selectedItem.pharmacy.name}
                </h5>
                <button className="btn-close" onClick={() => setSelectedItem(null)}></button>
              </div>
              <form onSubmit={handleReserve}>
                <div className="modal-body">
                  {checkoutMsg && <div className="alert alert-info small py-2">{checkoutMsg}</div>}

                  {!activeRes && (
                    <>
                      <div className="mb-2">
                        <label className="form-label small fw-semibold">Quantity (Max 5 packs · KES {selectedItem.price_kes}/pack)</label>
                        <input type="number" min="1" max={Math.min(5, selectedItem.available_quantity)} className="form-control" value={qty} onChange={(e) => setQty(Number(e.target.value))} />
                      </div>
                      {selectedItem.medicine.requires_prescription ? (
                        <div className="border rounded p-2 bg-light mb-2">
                          <div className="small fw-bold text-primary mb-1">Pre-Payment POM Rx Gate (Private Supabase Storage)</div>
                          <input type="file" accept="image/*" className="form-control form-control-sm mb-2" onChange={(e) => setRxFile(e.target.files[0])} required />
                          <div className="form-check">
                            <input type="checkbox" className="form-check-input" id="dpa" checked={dpaConsent} onChange={(e) => setDpaConsent(e.target.checked)} required />
                            <label className="form-check-label small" htmlFor="dpa">
                              I consent to encrypted Rx review under ODPC DPA 2019 and will present the original paper Rx at pickup.
                            </label>
                          </div>
                        </div>
                      ) : (
                        <div className="mb-2">
                          <label className="form-label small fw-semibold">M-Pesa Phone Number</label>
                          <input className="form-control" placeholder={user?.phone_number || '0712345678'} value={mpesaPhone} onChange={(e) => setMpesaPhone(e.target.value)} />
                        </div>
                      )}
                      <div className="small text-muted">
                        Zero escrow: payment goes directly to the pharmacy Paybill/Till. KRA eTIMS issued at counter.
                      </div>
                    </>
                  )}

                  {activeTx && (
                    <div className="border rounded p-2 bg-light mt-2">
                      <div className="small fw-bold mb-1">Sandbox Daraja Simulator ({activeTx.checkout_request_id})</div>
                      <div className="d-flex gap-2 mb-2">
                        <button type="button" className="btn btn-success btn-sm" onClick={() => simulateCallback(0)}>Simulate Paid (0)</button>
                        <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => simulateCallback(1037)}>Simulate Timeout (1037)</button>
                      </div>
                      <div className="border-top pt-2">
                        <div className="small fw-semibold">Or Paybill/Till Fallback ({activeRes.shortcode_type}: {activeRes.mpesa_shortcode}, Ref: {activeRes.reference_code})</div>
                        <div className="input-group input-group-sm mt-1">
                          <input className="form-control" placeholder="10-char M-Pesa TransID" value={manualTransId} onChange={(e) => setManualTransId(e.target.value)} />
                          <button type="button" className="btn btn-primary" onClick={submitManualTransId}>Submit TransID</button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-light" onClick={() => setSelectedItem(null)}>Close</button>
                  {!activeRes && (
                    <button type="submit" className="btn btn-success">
                      {selectedItem.medicine.requires_prescription ? 'Submit Rx for Review' : `Lock 12m & Pay KES ${(selectedItem.price_kes * qty).toFixed(2)}`}
                    </button>
                  )}
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
