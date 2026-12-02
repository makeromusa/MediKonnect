import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Topbar() {
  const { user, logout } = useAuth();

  return (
    <nav className="navbar navbar-expand-lg bg-white border-bottom px-4 py-2 shadow-sm">
      <div className="container-fluid px-0">
        <Link className="navbar-brand fw-bold d-flex align-items-center gap-2" style={{ color: '#19376d' }} to="/">
          <i className="bi bi-heart-pulse-fill text-success fs-4"></i>
          <span>MediKonnect</span>
          <span className="badge bg-success-subtle text-success border border-success-subtle fw-normal fs-6">Kenya</span>
        </Link>

        <div className="d-flex align-items-center gap-2">
          {user ? (
            <>
              <span className="badge bg-light text-dark border px-3 py-2">
                <i className="bi bi-person-circle me-1 text-primary"></i>
                {user.display_name || user.phone_number} &middot; {user.role}
              </span>
              <button className="btn btn-outline-danger btn-sm" onClick={logout}>
                <i className="bi bi-box-arrow-right me-1"></i>Logout
              </button>
            </>
          ) : (
            <Link className="btn btn-primary btn-sm px-3" style={{ backgroundColor: '#19376d', borderColor: '#19376d' }} to="/auth">
              <i className="bi bi-box-arrow-in-right me-1"></i>Login / Register
            </Link>
          )}
        </div>
      </div>
    </nav>
  );
}
