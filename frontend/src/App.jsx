import { Route, Routes } from 'react-router-dom';
import Topbar from './components/Topbar';
import Sidebar from './components/Sidebar';
import Footer from './components/Footer';
import MedicineSearchPage from './pages/MedicineSearchPage';
import AuthPage from './pages/AuthPage';
import PatientOrdersPage from './pages/PatientOrdersPage';
import PharmacyPortalPage from './pages/PharmacyPortalPage';

export default function App() {
  return (
    <div className="d-flex flex-column min-vh-100">
      <Topbar />
      <div className="d-flex flex-grow-1">
        <Sidebar />
        <main className="flex-grow-1 p-4">
          <Routes>
            <Route path="/" element={<MedicineSearchPage />} />
            <Route path="/auth" element={<AuthPage />} />
            <Route path="/orders" element={<PatientOrdersPage />} />
            <Route path="/pharmacy" element={<PharmacyPortalPage />} />
          </Routes>
        </main>
      </div>
      <Footer />
    </div>
  );
}
