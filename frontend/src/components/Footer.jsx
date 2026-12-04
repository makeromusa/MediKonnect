import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './Footer.css';

export default function Footer() {
  const { user } = useAuth();
  const year = new Date().getFullYear();

  return (
    <footer className="mk-footer mt-auto">
      <div className="container-fluid mk-footer__container">
        <div className="row gy-4 gx-lg-5 mk-footer__main">
          <div className="col-12 col-md-6 col-lg-3">
            <div className="mk-footer__brand d-flex align-items-center gap-2 mb-3">
              <span className="mk-footer__brand-mark">
                <i className="bi bi-heart-pulse-fill" aria-hidden="true"></i>
              </span>
              <span>MediKonnect Kenya</span>
            </div>
            <p className="mk-footer__copy mb-0">
              Regulated community pharmacy discovery, transparent pricing, and reserved counter pickup across Kenya.
            </p>
          </div>

          <div className="col-12 col-md-6 col-lg-3">
            <h2 className="mk-footer__heading">Compliance &amp; Privacy</h2>
            <ul className="mk-footer__list">
              <li className="mk-footer__list-item">
                <i className="bi bi-shield-check mk-footer__icon mk-footer__icon--green" aria-hidden="true"></i>
                <span>PPB Cap 244 &amp; Cap 245 Verified Premises</span>
              </li>
              <li className="mk-footer__list-item">
                <i className="bi bi-lock mk-footer__icon mk-footer__icon--terra" aria-hidden="true"></i>
                <span>ODPC Data Protection Act 2019 Compliant</span>
              </li>
              <li className="mk-footer__list-item">
                <i className="bi bi-file-medical mk-footer__icon mk-footer__icon--gold" aria-hidden="true"></i>
                <span>Encrypted Prescription Review (POM Gate)</span>
              </li>
            </ul>
          </div>

          <div className="col-12 col-md-6 col-lg-3">
            <h2 className="mk-footer__heading">Contact</h2>
            <ul className="mk-footer__contact-list">
              <li>
                <i className="bi bi-headset mk-footer__icon mk-footer__icon--green" aria-hidden="true"></i>
                <span>
                  <span className="mk-footer__contact-label">Support</span>
                  <a className="mk-footer__contact-link" href="mailto:support@medi-konnect-six.vercel.app">
                    support@medi-konnect-six.vercel.app
                  </a>
                </span>
              </li>
              <li>
                <i className="bi bi-shield-lock mk-footer__icon mk-footer__icon--terra" aria-hidden="true"></i>
                <span>
                  <span className="mk-footer__contact-label">Privacy</span>
                  <a className="mk-footer__contact-link" href="mailto:privacy@medi-konnect-six.vercel.app">
                    privacy@medi-konnect-six.vercel.app
                  </a>
                </span>
              </li>
            </ul>
          </div>

          <div className="col-12 col-md-6 col-lg-3">
            <h2 className="mk-footer__heading">Payments &amp; Portals</h2>
            <p className="mk-footer__copy mb-3">
              Zero escrow: M-Pesa Paybill/Till payments settle directly to the dispensing pharmacy. KRA eTIMS receipts are issued at counter pickup.
            </p>
            <div className="d-flex flex-column align-items-start gap-2">
              {user?.role === 'PHARMACY' ? (
                <Link to="/pharmacy" className="mk-footer__nav-link">
                  Pharmacy Operations Portal
                </Link>
              ) : (
                <>
                  <Link to="/" className="mk-footer__nav-link">
                    Find Medicine
                  </Link>
                  {user?.role === 'PATIENT' ? (
                    <Link to="/orders" className="mk-footer__nav-link">
                      My Reservations
                    </Link>
                  ) : (
                    <Link to="/pharmacy/login" className="mk-footer__nav-link">
                      Pharmacy Portal
                    </Link>
                  )}
                </>
              )}
            </div>
          </div>
        </div>

        <div className="mk-footer__bottom d-flex flex-column flex-sm-row justify-content-between align-items-center gap-2">
          <span>&copy; {year} MediKonnect Kenya. All rights reserved.</span>
          <span className="mk-footer__credit">Designed by Asman Musa</span>
        </div>
      </div>
    </footer>
  );
}
