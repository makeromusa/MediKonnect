import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Sidebar() {
  const { user } = useAuth();
  const navClass = ({ isActive }) => `nav-link d-flex align-items-center gap-2 mk-nav-link ${isActive ? 'active' : ''}`;

  return (
    <aside className="mk-sidebar p-3 d-none d-md-block">
      <div className="text-uppercase text-muted small fw-bold mb-3 px-2">MediKonnect Menu</div>
      <nav className="nav flex-column">
        <NavLink to="/" className={navClass} end>
          <i className="bi bi-search"></i> Find Medicine (UI 1)
        </NavLink>
        {user?.role === 'PATIENT' && (
          <NavLink to="/orders" className={navClass}>
            <i className="bi bi-bag-check"></i> My Reservations
          </NavLink>
        )}
        {user?.role === 'PHARMACY' && (
          <NavLink to="/pharmacy" className={navClass}>
            <i className="bi bi-shop"></i> Pharmacy Portal (UI 2)
          </NavLink>
        )}
        <a
          href="http://127.0.0.1:8000/admin/"
          target="_blank"
          rel="noreferrer"
          className="nav-link d-flex align-items-center gap-2 mk-nav-link mt-2 border-top pt-3"
        >
          <i className="bi bi-shield-check text-success"></i> PPB Django Admin (UI 3)
        </a>
        <a
          href="http://127.0.0.1:8000/api/docs/"
          target="_blank"
          rel="noreferrer"
          className="nav-link d-flex align-items-center gap-2 mk-nav-link"
        >
          <i className="bi bi-file-earmark-code text-primary"></i> Swagger API Docs
        </a>
      </nav>
    </aside>
  );
}
