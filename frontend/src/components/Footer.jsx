import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Footer() {
  const { user } = useAuth();
  const year = new Date().getFullYear();

  return (
    <footer className="bg-white border-top mt-auto pt-4 pb-3 px-3 px-md-4 text-muted small">
      <div className="container-fluid px-0">
        <div className="row g-3 pb-3 border-bottom">
          <div className="col-md-4">
            <div className="fw-bold d-flex align-items-center gap-2 mb-1" style={{ color: '#19376d' }}>
              <i className="bi bi-heart-pulse-fill text-success"></i>
              <span>MediKonnect Kenya</span>
            </div>
            <p className="mb-0">
              Pharmacy discovery, transparent pricing, and reserved counter-pickup workflows across Kenya.
            </p>
          </div>

          <div className="col-md-4">
            <div className="fw-semibold text-dark mb-1">Compliance &amp; Privacy</div>
            <ul className="list-unstyled mb-0">
              <li><i className="bi bi-shield-check text-success me-1"></i>PPB Cap 244 &amp; Cap 245 verification workflow</li>
              <li><i className="bi bi-lock text-primary me-1"></i>Data Protection Act 2019 privacy practices</li>
              <li><i className="bi bi-file-medical text-secondary me-1"></i>Prescription review workflow for POM medicines</li>
            </ul>
            <p className="small text-muted mt-2 mb-0">
              These are product workflows, not claims that sample facilities are licensed or that regulatory compliance has been certified.
            </p>
          </div>

          <div className="col-md-4">
            <div className="fw-semibold text-dark mb-1">Payments &amp; Portals</div>
            <p className="mb-1">
              M-Pesa uses sandbox transactions only. No real funds settle and no KRA eTIMS receipt is issued.
            </p>
            <div className="d-flex flex-wrap gap-3">
              {user?.role === 'PHARMACY' ? (
                <Link to="/pharmacy" className="text-decoration-none fw-semibold" style={{ color: '#19376d' }}>
                  Pharmacy Operations Portal
                </Link>
              ) : (
                <>
                  <Link to="/" className="text-decoration-none fw-semibold" style={{ color: '#19376d' }}>
                    Find Medicine
                  </Link>
                  {user?.role === 'PATIENT' ? (
                    <Link to="/orders" className="text-decoration-none fw-semibold" style={{ color: '#19376d' }}>
                      My Reservations
                    </Link>
                  ) : (
                    <Link to="/pharmacy/login" className="text-decoration-none fw-semibold" style={{ color: '#19376d' }}>
                      Pharmacy Portal
                    </Link>
                  )}
                </>
              )}
            </div>
          </div>
        </div>

        <div className="d-flex flex-column flex-sm-row justify-content-between align-items-center pt-3 gap-2">
          <span>&copy; {year} MediKonnect Kenya. All rights reserved.</span>
          <span className="fw-semibold text-dark">Designed by Asman Musa</span>
        </div>
        <p className="small text-muted text-center mt-2 mb-0">
          Pharmacy locations and stock are fictional samples. Do not rely on them for real medicine availability or care.
        </p>
      </div>
    </footer>
  );
}
