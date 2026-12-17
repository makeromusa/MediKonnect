import { Suspense, lazy, useEffect } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import Topbar from './components/Topbar';
import Sidebar from './components/Sidebar';
import Footer from './components/Footer';
import { useAuth } from './context/AuthContext';

const MedicineSearchPage = lazy(() => import('./pages/MedicineSearchPage'));
const AuthPage = lazy(() => import('./pages/AuthPage'));
const PharmacyAuthPage = lazy(() => import('./pages/PharmacyAuthPage'));
const PatientOrdersPage = lazy(() => import('./pages/PatientOrdersPage'));
const PharmacyPortalPage = lazy(() => import('./pages/PharmacyPortalPage'));

function RequireRole({ role, redirectTo, children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to={redirectTo} replace />;
  if (user.role !== role) {
    return <Navigate to={user.role === 'PHARMACY' ? '/pharmacy' : '/'} replace />;
  }
  return children;
}

function PublicOrPatientOnly({ children }) {
  const { user } = useAuth();
  if (user?.role === 'PHARMACY') return <Navigate to="/pharmacy" replace />;
  return children;
}

function DocumentTitleSync() {
  const { pathname } = useLocation();
  useEffect(() => {
    const titles = {
      '/': 'MediKonnect Kenya | Find Verified Pharmacy Stock',
      '/auth': 'Patient Sign In | MediKonnect Kenya',
      '/orders': 'My Reservations | MediKonnect Kenya',
      '/pharmacy/login': 'Pharmacy Portal Sign In | MediKonnect Kenya',
      '/pharmacy': 'Pharmacy Operations Portal | MediKonnect Kenya',
    };
    document.title = titles[pathname] || 'MediKonnect Kenya';
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <div className="d-flex flex-column min-vh-100">
      <DocumentTitleSync />
      <Topbar />
      <div className="d-flex flex-grow-1">
        <Sidebar />
        <main className="flex-grow-1 p-3 p-md-4">
          <Suspense fallback={<div className="text-center py-5 text-muted">Loading...</div>}>
            <Routes>
              <Route
                path="/"
                element={
                  <PublicOrPatientOnly>
                    <MedicineSearchPage />
                  </PublicOrPatientOnly>
                }
              />
              <Route
                path="/auth"
                element={
                  <PublicOrPatientOnly>
                    <AuthPage />
                  </PublicOrPatientOnly>
                }
              />
              <Route
                path="/orders"
                element={
                  <RequireRole role="PATIENT" redirectTo="/auth">
                    <PatientOrdersPage />
                  </RequireRole>
                }
              />
              <Route path="/pharmacy/login" element={<PharmacyAuthPage />} />
              <Route
                path="/pharmacy"
                element={
                  <RequireRole role="PHARMACY" redirectTo="/pharmacy/login">
                    <PharmacyPortalPage />
                  </RequireRole>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </main>
      </div>
      <Footer />
    </div>
  );
}
