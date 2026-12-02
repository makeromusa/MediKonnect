import { useEffect, useState } from 'react';
import api from '../api';

export default function AdminConsolePage() {
  const [pharmacies, setPharmacies] = useState([]);
  const [payments, setPayments] = useState([]);

  const loadData = async () => {
    const [pRes, mRes] = await Promise.all([
      api.get('/admin/pharmacies/'),
      api.get('/payments/admin/audit/'),
    ]);
    setPharmacies(pRes.data.results || pRes.data);
    setPayments(mRes.data.results || mRes.data);
  };

  useEffect(() => {
    loadData();
  }, []);

  const toggleVerify = async (id, nextState) => {
    await api.patch(`/admin/pharmacies/${id}/verify/`, { is_verified: nextState });
    loadData();
  };

  return (
    <div>
      <h4 className="fw-bold mb-3">PPB Admin &amp; M-Pesa Audit Console</h4>

      <div className="card border-0 shadow-sm mb-4">
        <div className="card-header bg-white fw-bold">Pharmacy PPB License Verification</div>
        <div className="card-body table-responsive">
          <table className="table align-middle small">
            <thead>
              <tr>
                <th>Pharmacy</th>
                <th>Estate</th>
                <th>Premises PPB</th>
                <th>Pharmacist PPB</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {pharmacies.map((p) => (
                <tr key={p.id}>
                  <td className="fw-semibold">{p.name}</td>
                  <td>{p.estate}</td>
                  <td>{p.ppb_premises_no}</td>
                  <td>{p.pharmacist_ppb_no}</td>
                  <td>{p.is_verified ? <span className="badge bg-success">Verified</span> : <span className="badge bg-warning text-dark">Pending</span>}</td>
                  <td>
                    <button
                      className={`btn btn-sm ${p.is_verified ? 'btn-outline-danger' : 'btn-success'}`}
                      onClick={() => toggleVerify(p.id, !p.is_verified)}
                    >
                      {p.is_verified ? 'Suspend' : 'Approve PPB'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card border-0 shadow-sm">
        <div className="card-header bg-white fw-bold">M-Pesa Daraja Transaction Audit Log</div>
        <div className="card-body table-responsive">
          <table className="table align-middle small">
            <thead>
              <tr>
                <th>Order</th>
                <th>CheckoutRequestID</th>
                <th>Phone</th>
                <th>Amount (KES)</th>
                <th>Receipt</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {payments.map((tx) => (
                <tr key={tx.id}>
                  <td>#{tx.order}</td>
                  <td><code>{tx.checkout_request_id}</code></td>
                  <td>{tx.phone_number}</td>
                  <td>{tx.amount}</td>
                  <td>{tx.mpesa_receipt_number || '-'}</td>
                  <td><span className="badge bg-secondary">{tx.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
