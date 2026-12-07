import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, Marker, Popup, TileLayer } from 'react-leaflet';
import L from 'leaflet';
import api from '../api';
import { useAuth } from '../context/AuthContext';
import CountdownTimer from '../components/CountdownTimer';
import { compressRxImage } from '../utils/compressImage';

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

const DEFAULT_COUNTIES = [
  'Mombasa', 'Kwale', 'Kilifi', 'Tana River', 'Lamu', 'Taita-Taveta', 'Garissa', 'Wajir',
  'Mandera', 'Marsabit', 'Isiolo', 'Meru', 'Tharaka-Nithi', 'Embu', 'Kitui', 'Machakos',
  'Makueni', 'Nyandarua', 'Nyeri', 'Kirinyaga', "Murang'a", 'Kiambu', 'Turkana',
  'West Pokot', 'Samburu', 'Trans Nzoia', 'Uasin Gishu', 'Elgeyo-Marakwet', 'Nandi',
  'Baringo', 'Laikipia', 'Nakuru', 'Narok', 'Kajiado', 'Kericho', 'Bomet', 'Kakamega',
  'Vihiga', 'Bungoma', 'Busia', 'Siaya', 'Kisumu', 'Homa Bay', 'Migori', 'Kisii',
  'Nyamira', 'Nairobi',
];

export default function MedicineSearchPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [estate, setEstate] = useState('');
  const [counties, setCounties] = useState(DEFAULT_COUNTIES);
  const [countyLoadError, setCountyLoadError] = useState('');
  const [openOnly, setOpenOnly] = useState(true);
  const [userCoords, setUserCoords] = useState(null);
  const [gpsLoading, setGpsLoading] = useState(false);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchError, setSearchError] = useState('');
  const [retryCount, setRetryCount] = useState(0);

  const [trustPharmacy, setTrustPharmacy] = useState(null);
  const [selectedItem, setSelectedItem] = useState(null);
  const [qty, setQty] = useState(1);
  const [rxFile, setRxFile] = useState(null);
  const [rxInfo, setRxInfo] = useState('');
  const [dpaConsent, setDpaConsent] = useState(false);
  const [mpesaPhone, setMpesaPhone] = useState('');
  const [checkoutMsg, setCheckoutMsg] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [activeRes, setActiveRes] = useState(null);
  const [activeTx, setActiveTx] = useState(null);
  const [manualTransId, setManualTransId] = useState('');

  const fetchMedicines = useCallback(async (signal) => {
    setLoading(true);
    setSearchError('');
    try {
      const params = { q: query.trim(), estate, open_now: openOnly };
      if (userCoords) {
        params.lat = userCoords.lat;
        params.lng = userCoords.lng;
      }
      const { data } = await api.get('/medicines/search/', { params, signal });
      setResults(data.results || []);
    } catch {
      if (signal?.aborted) return;
      setResults([]);
      setSearchError('Could not load pharmacy availability. Check your connection and try again.');
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [query, estate, openOnly, userCoords]);

  useEffect(() => {
    api.get('/medicines/counties/')
      .then(({ data }) => {
        if (Array.isArray(data) && data.length > 0) setCounties(data);
      })
      .catch(() => {});

    if (navigator.permissions && navigator.geolocation) {
      navigator.permissions
        .query({ name: 'geolocation' })
        .then((res) => {
          if (res.state === 'granted') {
            navigator.geolocation.getCurrentPosition(
              (pos) => setUserCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
              () => {},
              { enableHighAccuracy: true, timeout: 8000 }
            );
          }
        })
        .catch(() => {});
    }
  }, []);

  useEffect(() => {
    if (query.trim().length < 3) {
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => fetchMedicines(controller.signal), 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, fetchMedicines, retryCount]);

  const toggleGpsLocation = () => {
    if (userCoords) {
      setUserCoords(null);
      return;
    }
    if (!navigator.geolocation) return;
    setGpsLoading(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setUserCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude });
        setGpsLoading(false);
      },
      () => setGpsLoading(false),
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  const handleRxSelect = async (file) => {
    if (!file) {
      setRxFile(null);
      setRxInfo('');
      return;
    }
    const compressed = await compressRxImage(file);
    setRxFile(compressed);
    const origKb = Math.round(file.size / 1024);
    const newKb = Math.round(compressed.size / 1024);
    setRxInfo(
      newKb < origKb
        ? `Optimized for upload: ${origKb} KB -> ${newKb} KB`
        : `Ready to upload: ${newKb} KB`
    );
  };

  const handleReserve = async (e) => {
    e.preventDefault();
    if (!user) return navigate('/auth');
    setCheckoutMsg('');
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('pharmacy_id', selectedItem.pharmacy.id);
      formData.append('items', JSON.stringify([{ inventory_item_id: selectedItem.id, quantity: qty }]));
      if (selectedItem.medicine.requires_prescription) {
        if (!rxFile || !dpaConsent) {
          setCheckoutMsg('Prescription photo and ODPC DPA 2019 consent are required for POM.');
          setSubmitting(false);
          return;
        }
        formData.append('prescription_image', rxFile);
        formData.append('dpa_consent', 'true');
      }

      const { data: res } = await api.post('/reservations/', formData);
      setActiveRes(res);

      if (res.status === 'PENDING_RX') {
        setCheckoutMsg(`Reservation ${res.reference_code} submitted for Pharmacist Rx Review (15-min SLA).`);
        return;
      }

      const { data: tx } = await api.post('/payments/stk-push/', {
        reservation_id: res.id,
        phone_number: mpesaPhone || user.phone_number,
      });
      setActiveTx(tx);
      setCheckoutMsg(`M-Pesa STK Push sent for ${res.reference_code}. Complete payment on your phone or enter your Paybill/Till TransID below.`);
    } catch (err) {
      setCheckoutMsg(err.response?.data?.detail || 'Reservation failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const submitManualTransId = async () => {
    if (!activeRes || !manualTransId.trim()) return;
    try {
      await api.post('/payments/manual-transid/', {
        reservation_id: activeRes.id,
        mpesa_receipt_number: manualTransId.trim(),
      });
      setCheckoutMsg('Manual TransID submitted for pharmacist verification.');
      setTimeout(() => {
        setSelectedItem(null);
        navigate('/orders');
      }, 1000);
    } catch (err) {
      setCheckoutMsg(err.response?.data?.detail || 'Could not submit TransID.');
    }
  };

  return (
    <div>
      {/* Hero Search */}
      <div className="mk-hero rounded-3 p-4 mb-4 shadow-sm">
        <h3 className="fw-bold mb-1">Find Verified Community Pharmacy Stock</h3>
        <p className="mb-3 opacity-75 small">
          Search by medicine or generic molecule name (minimum 3 characters). PPB-verified pharmacies only.
        </p>
        <div className="row g-2 align-items-center">
          <div className="col-md-5">
            <label className="visually-hidden" htmlFor="medicine-search">Search medicine or generic molecule</label>
            <input
              id="medicine-search"
              className="form-control form-control-lg"
              placeholder="Search medicine or molecule (e.g. Paracetamol, Amoxicillin, Metformin)..."
              value={query}
              onChange={(e) => {
                const value = e.target.value;
                setQuery(value);
                if (value.trim().length < 3) {
                  setResults([]);
                  setSearchError('');
                  setLoading(false);
                }
              }}
            />
          </div>
          <div className="col-md-3">
            <label className="visually-hidden" htmlFor="estate-filter">Filter by county</label>
            <select className="form-select form-select-lg" value={estate} onChange={(e) => setEstate(e.target.value)}>
              <option value="">All Counties</option>
              {counties.map((county) => <option key={county} value={county}>{county}</option>)}
            </select>
          </div>
          <div className="col-md-2">
            <button
              type="button"
              className={`btn btn-lg w-100 ${userCoords ? 'btn-warning text-dark fw-semibold' : 'btn-outline-light'}`}
              onClick={toggleGpsLocation}
              disabled={gpsLoading}
            >
              <i className="bi bi-geo-alt-fill me-1"></i>
              {gpsLoading ? 'Locating...' : userCoords ? 'GPS Active' : 'Near Me'}
            </button>
          </div>
          <div className="col-md-2 d-flex align-items-center gap-2">
            <div className="form-check form-switch text-white">
              <input className="form-check-input" type="checkbox" id="openNow" checked={openOnly} onChange={(e) => setOpenOnly(e.target.checked)} />
              <label className="form-check-label fw-semibold" htmlFor="openNow">Open Now</label>
            </div>
          </div>
        </div>
        {countyLoadError && <div className="small mt-2" role="status">{countyLoadError}</div>}
        {!userCoords && (
          <div className="small mt-2 opacity-75">
            <i className="bi bi-geo-alt me-1"></i>
            Allow location access via <strong>Near Me</strong> to sort pharmacies by distance (km away).
          </div>
        )}
      </div>

      {/* Interactive Map */}
      {results.length > 0 && (
        <div className="card border-0 shadow-sm mb-4">
          <div className="card-body p-2">
            <MapContainer
              center={userCoords ? [userCoords.lat, userCoords.lng] : [-0.5, 37.9]}
              zoom={userCoords ? 12 : 6}
              scrollWheelZoom={false}
              attributionControl={false}
            >
              <TileLayer
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {results.map((item) => (
                <Marker key={item.id} position={[Number(item.pharmacy.latitude), Number(item.pharmacy.longitude)]}>
                  <Popup>
                    <strong>{item.pharmacy.name}</strong><br />
                    {item.medicine.molecule_name} &middot; KES {item.price_kes}
                    {item.distance_km !== null && item.distance_km !== undefined && (
                      <><br /><span className="text-primary fw-semibold">{item.distance_km} km away</span></>
                    )}
                    <br /><small>{item.freshness_label}</small>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        </div>
      )}

      {/* Search Results */}
      {query.trim().length < 3 ? (
        <div className="card border-0 shadow-sm p-4 text-center text-muted">
          <i className="bi bi-search fs-2 text-primary mb-2"></i>
          <div className="fw-semibold">Enter at least 3 characters above to search verified pharmacy stock.</div>
          <small>MediKonnect displays factual availability and pricing from licensed community pharmacies.</small>
        </div>
      ) : loading ? (
        <div className="text-center py-5 text-muted">Searching PPB-verified pharmacies...</div>
      ) : searchError ? (
        <div className="alert alert-danger d-flex justify-content-between align-items-center gap-3" role="alert">
          <span>{searchError}</span>
          <button className="btn btn-outline-danger btn-sm flex-shrink-0" onClick={() => setRetryCount((count) => count + 1)}>
            Retry
          </button>
        </div>
      ) : results.length === 0 ? (
        <div className="text-center py-4 text-muted">
          No verified open pharmacies matched "{query}".
        </div>
      ) : (
        <div className="row g-3">
          {results.map((item) => (
            <div className="col-md-6 col-lg-4" key={item.id}>
              <div className="card border-0 shadow-sm h-100 mk-card-hover">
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
                        <i className="bi bi-info-circle-fill text-warning me-1"></i>
                        {item.pharmacy.name}
                      </span>
                      <button className="btn btn-link btn-sm p-0 text-decoration-none" onClick={() => setTrustPharmacy(item.pharmacy)}>
                        PPB License
                      </button>
                    </div>
                    <div className="text-muted">
                      {counties.includes(item.pharmacy.estate)
                        ? `${item.pharmacy.estate} County`
                        : item.pharmacy.estate} &middot;{' '}
                      <span className={item.pharmacy.is_open_now ? 'text-success fw-semibold' : 'text-danger fw-semibold'}>
                        {item.pharmacy.is_open_now ? 'Open Now' : 'Closed'}
                      </span>
                      {item.distance_km !== null && item.distance_km !== undefined && (
                        <span className="badge bg-primary-subtle text-primary ms-2">
                          <i className="bi bi-geo-alt me-1"></i>{item.distance_km} km away
                        </span>
                      )}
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
                        setQty(1);
                        setRxFile(null);
                        setRxInfo('');
                        setDpaConsent(false);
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
                <p><strong>Expiry Date:</strong> {trustPharmacy.ppb_expiry_date || 'Not provided'}</p>
                <p className="text-muted mb-0">Verified against Pharmacy and Poisons Board (Cap 244) records.</p>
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
                  Reserve {selectedItem.medicine.molecule_name} ({selectedItem.pharmacy.name})
                </h5>
                <button className="btn-close" onClick={() => setSelectedItem(null)}></button>
              </div>
              <form onSubmit={handleReserve}>
                <div className="modal-body">
                  {checkoutMsg && <div className="alert alert-info small py-2">{checkoutMsg}</div>}

                  {!activeRes && (
                    <>
                      <div className="mb-3">
                        <label className="form-label small fw-semibold">
                          Quantity (Max 5 packs, KES {selectedItem.price_kes}/pack)
                        </label>
                        <input
                          type="number"
                          min="1"
                          max={Math.min(5, selectedItem.available_quantity)}
                          className="form-control"
                          value={qty}
                          onChange={(e) => setQty(Number(e.target.value))}
                        />
                      </div>
                      {selectedItem.medicine.requires_prescription ? (
                        <div className="border rounded p-3 bg-light mb-2">
                          <div className="small fw-bold text-primary mb-1">
                            Prescription Upload Required (POM)
                          </div>
                          <input
                            type="file"
                            accept="image/*"
                            className="form-control form-control-sm mb-2"
                            onChange={(e) => handleRxSelect(e.target.files[0])}
                            required
                          />
                          {rxInfo && <div className="small text-success mb-2">{rxInfo}</div>}
                          <div className="form-check">
                            <input
                              type="checkbox"
                              className="form-check-input"
                              id="dpa"
                              checked={dpaConsent}
                              onChange={(e) => setDpaConsent(e.target.checked)}
                              required
                            />
                            <label className="form-check-label small" htmlFor="dpa">
                              I consent to encrypted prescription review under ODPC DPA 2019 and will present the original paper Rx at pickup.
                            </label>
                          </div>
                        </div>
                      ) : (
                        <div className="mb-3">
                          <label className="form-label small fw-semibold">M-Pesa Phone Number</label>
                          <input
                            className="form-control"
                            placeholder={user?.phone_number || '0712345678'}
                            value={mpesaPhone}
                            onChange={(e) => setMpesaPhone(e.target.value)}
                          />
                        </div>
                      )}
                      <div className="small text-muted">
                        Direct Paybill/Till payment to the pharmacy. KRA eTIMS receipt is issued at counter pickup.
                      </div>
                    </>
                  )}

                  {activeRes?.status === 'PENDING_PAYMENT' && activeRes.expires_at && (
                    <div className="d-flex justify-content-between align-items-center bg-warning-subtle rounded p-2 mb-2 small">
                      <span className="fw-semibold">Stock Lock Time Remaining</span>
                      <CountdownTimer expiresAt={activeRes.expires_at} />
                    </div>
                  )}

                  {activeRes?.status === 'PENDING_PAYMENT' && (
                    <div className="border rounded p-3 bg-light mt-2">
                      <div className="small fw-bold mb-2">Payment options</div>
                      {activeTx && (
                        <p className="small text-muted mb-2">
                          Complete the prompt on your phone. The reservation status will update after M-Pesa confirms payment.
                        </p>
                      )}
                      <div className="border-top pt-2">
                        <div className="small fw-semibold">
                          Or Paybill/Till Manual Entry ({activeRes.shortcode_type}: {activeRes.mpesa_shortcode}, Ref: {activeRes.reference_code})
                        </div>
                        <div className="input-group input-group-sm mt-1">
                          <input
                            className="form-control"
                            placeholder="10-char M-Pesa TransID"
                            value={manualTransId}
                            onChange={(e) => setManualTransId(e.target.value)}
                          />
                          <button type="button" className="btn btn-primary" onClick={submitManualTransId}>Submit TransID</button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-light" onClick={() => setSelectedItem(null)}>Close</button>
                  {!activeRes && (
                    <button type="submit" className="btn btn-success" disabled={submitting}>
                      {submitting
                        ? 'Processing...'
                        : selectedItem.medicine.requires_prescription
                        ? 'Submit Rx for Review'
                        : `Lock 12m & Pay KES ${(selectedItem.price_kes * qty).toFixed(2)}`}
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
