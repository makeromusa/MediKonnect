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
              A demo of pharmacy discovery, sample pricing, and reserved pickup flows across Kenya.
            </p>
          </div>

          <div className="col-md-4">
            <div className="fw-semibold text-dark mb-1">Demo environment</div>
            <p className="mb-0">
              Pharmacy locations and stock are fictional samples. Do not rely on this directory for real medicine availability or care.
            </p>
          </div>

          <div className="col-md-4">
            <div className="fw-semibold text-dark mb-1">Payments &amp; Portals</div>
            <p className="mb-1">
              Payments use a sandbox flow for testing only. No real payment or pickup is made.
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
      </div>
    </footer>
  );
}
