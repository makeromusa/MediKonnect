import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Topbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    const wasPharmacy = user?.role === 'PHARMACY';
    logout();
    navigate(wasPharmacy ? '/pharmacy/login' : '/');
  };

  return (
    <nav className="navbar navbar-expand-md bg-white border-bottom px-3 px-md-4 py-2 shadow-sm">
      <div className="container-fluid px-0">
        <Link
          className="navbar-brand fw-bold d-flex align-items-center gap-2"
          style={{ color: '#19376d' }}
          to={user?.role === 'PHARMACY' ? '/pharmacy' : '/'}
        >
          <i className="bi bi-heart-pulse-fill text-success fs-4"></i>
          <span>MediKonnect</span>
          <span className="badge bg-success-subtle text-success border border-success-subtle fw-normal small">
            Kenya
          </span>
        </Link>

        {/* Mobile quick links */}
        <div className="d-flex d-md-none align-items-center gap-2">
          {user?.role === 'PHARMACY' ? (
            <NavLink className="btn btn-sm btn-outline-primary" to="/pharmacy">Portal</NavLink>
          ) : (
            <>
              <NavLink className="btn btn-sm btn-outline-primary" to="/">Search</NavLink>
              {user?.role === 'PATIENT' && (
                <NavLink className="btn btn-sm btn-outline-primary" to="/orders">Orders</NavLink>
              )}
            </>
          )}
        </div>

        <div className="d-flex align-items-center gap-2">
          {user ? (
            <>
              <span className="badge bg-light text-dark border px-3 py-2 d-none d-sm-inline-flex align-items-center">
                <i className="bi bi-person-circle me-1 text-primary"></i>
                {user.display_name || user.phone_number}
              </span>
              <button className="btn btn-outline-danger btn-sm" onClick={handleLogout}>
                <i className="bi bi-box-arrow-right me-1"></i>Logout
              </button>
            </>
          ) : (
            <div className="d-flex align-items-center gap-2">
              <Link className="btn btn-outline-secondary btn-sm d-none d-sm-inline-flex align-items-center" to="/pharmacy/login">
                <i className="bi bi-shop me-1"></i>Pharmacy Portal
              </Link>
              <Link
                className="btn btn-primary btn-sm px-3"
                style={{ backgroundColor: '#19376d', borderColor: '#19376d' }}
                to="/auth"
              >
                <i className="bi bi-box-arrow-in-right me-1"></i>Sign In
              </Link>
            </div>
          )}
        </div>
      </div>
    </nav>
  );
}
