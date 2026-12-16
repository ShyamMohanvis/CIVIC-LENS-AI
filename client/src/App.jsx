import { lazy, Suspense } from 'react';
import { Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';

// Components
import MainLayout from './components/MainLayout';

const Home = lazy(() => import('./pages/Home'));
const Login = lazy(() => import('./pages/Login'));
const RegisterComplaint = lazy(() => import('./pages/RegisterComplaint'));
const TrackComplaint = lazy(() => import('./pages/TrackComplaint'));
const SOS = lazy(() => import('./pages/SOS'));
const VoiceReport = lazy(() => import('./pages/VoiceReport'));
const EmergencyDashboard = lazy(() => import('./pages/EmergencyDashboard'));
const Admin = lazy(() => import('./pages/Admin'));
const CitizenDashboard = lazy(() => import('./pages/CitizenDashboard'));
const AppealCenter = lazy(() => import('./pages/AppealCenter'));
const OperatorDashboard = lazy(() => import('./pages/OperatorDashboard'));
const MunicipalAdminDashboard = lazy(() => import('./pages/MunicipalAdminDashboard'));
const StateAdminDashboard = lazy(() => import('./pages/StateAdminDashboard'));

function App() {
  return (
    <AuthProvider>
      {import.meta.env.VITE_CIVIC_TRIAL === 'true' &&
        <div role="note" className="bg-amber-100 text-amber-950 text-center text-sm px-3 py-2">
          Local test only · Separate records · No emergency dispatch
        </div>}
      <Suspense fallback={<div role="status" className="p-6">Loading…</div>}>
      <Routes>
        {/* IMMERSIVE ROUTES (No Navbar, Footer, or SOS to allow 100vh HUD/Gateway) */}
        <Route element={<MainLayout hideNavbar={true} hideFooter={true} hideFloatingSOS={true} />}>
          <Route path="/register" element={<RegisterComplaint />} />
          <Route path="/login" element={<Login />} />
        </Route>

        <Route element={<MainLayout />}>
          {/* PUBLIC ROUTES - No login required */}
          <Route path="/" element={<Home />} />
          <Route path="/track" element={<TrackComplaint />} />
          <Route path="/sos" element={<SOS />} />
          <Route path="/voice" element={<VoiceReport />} />

          <Route path="/admin" element={<ProtectedRoute allowedRoles={['MUNICIPAL_ADMIN','STATE_ADMIN']}><Admin /></ProtectedRoute>} />

          {/* CITIZEN DASHBOARD - Login required to see all complaints */}
          <Route
            path="/dashboard/citizen"
            element={
              <ProtectedRoute allowedRoles={['CITIZEN']}>
                <CitizenDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/dashboard/appeal"
            element={
              <ProtectedRoute allowedRoles={['CITIZEN']}>
                <AppealCenter />
              </ProtectedRoute>
            }
          />

          {/* MUNICIPAL OPERATOR ROUTES - Login required */}
          <Route
            path="/dashboard/operator"
            element={
              <ProtectedRoute allowedRoles={['MUNICIPAL_OPERATOR']}>
                <OperatorDashboard />
              </ProtectedRoute>
            }
          />

          {/* MUNICIPAL ADMIN ROUTES - Login required */}
          <Route
            path="/dashboard/admin"
            element={
              <ProtectedRoute allowedRoles={['MUNICIPAL_ADMIN']}>
                <MunicipalAdminDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/emergency-dashboard"
            element={
              <ProtectedRoute allowedRoles={['MUNICIPAL_ADMIN', 'STATE_ADMIN']}>
                <EmergencyDashboard />
              </ProtectedRoute>
            }
          />

          {/* STATE ADMIN ROUTES - Login required */}
          <Route
            path="/dashboard/state"
            element={
              <ProtectedRoute allowedRoles={['STATE_ADMIN']}>
                <StateAdminDashboard />
              </ProtectedRoute>
            }
          />
        </Route>
      </Routes>
      </Suspense>
    </AuthProvider>
  );
}

export default App;
