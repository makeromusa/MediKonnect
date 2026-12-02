import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Sidebar() {
  const { user } = useAuth();
  const navClass = ({ isActive }) =>
    `nav-link d-flex align-items-center gap-2 mk-nav-link ${isActive ? 'active' : ''}`;

  return (
    <aside className="mk-sidebar p-3 d-none d-md-block">
      <div className="text-uppercase text-muted small fw-bold mb-3 px-2">
        {user?.role === 'PHARMACY' ? 'Pharmacy Operations' : 'Patient Navigation'}
      </div>
      <nav className="nav flex-column">
        {user?.role === 'PHARMACY' ? (
          <NavLink to="/pharmacy" className={navClass} end>
            <i className="bi bi-shop"></i> Pharmacy Portal
          </NavLink>
        ) : (
          <>
            <NavLink to="/" className={navClass} end>
              <i className="bi bi-search"></i> Find Medicine
            </NavLink>
            {user?.role === 'PATIENT' && (
              <NavLink to="/orders" className={navClass}>
                <i className="bi bi-bag-check"></i> My Reservations
              </NavLink>
            )}
          </>
        )}
      </nav>
    </aside>
  );
}
