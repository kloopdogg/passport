import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  useNavigate,
} from 'react-router-dom';
import { useEffect, useState } from 'react';
import {
  useMsal,
  MsalAuthenticationTemplate,
  useIsAuthenticated,
} from '@azure/msal-react';
import { InteractionRequiredAuthError, InteractionType } from '@azure/msal-browser';

import { loginRequest } from './auth/msalConfig';
import { getMe, setAuthToken } from './api/client';
import { Layout } from './components/Layout';
import { LoginPage } from './pages/LoginPage';
import { MockAuthPage } from './pages/MockAuthPage';
import { PassportPage } from './pages/PassportPage';
import { CohortPage } from './pages/CohortPage';
import { ArchitectPassportPage } from './pages/ArchitectPassportPage';
import { AdminUsersPage } from './pages/AdminUsersPage';
import { AdminCatalogPage } from './pages/AdminCatalogPage';
import { AdminStampEditPage } from './pages/AdminStampEditPage';
import { NotFoundPage } from './pages/NotFoundPage';

function RoleRedirect() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const isAuthenticated = mockAuthEnabled ? !!sessionStorage.getItem('mock_user') : useIsAuthenticated();

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    async function loadUser() {
      try {
        let data;
        if (mockAuthEnabled) {
          const mockUserStr = sessionStorage.getItem('mock_user');
          data = mockUserStr ? JSON.parse(mockUserStr) : null;
        } else {
          data = await getMe();
        }

        if (!data) {
          navigate('/login');
          return;
        }

        if (data.role === 'architect') {
          navigate('/passport');
        } else if (data.role === 'manager') {
          navigate('/cohort');
        } else if (data.role === 'admin') {
          navigate('/admin/users');
        }
      } catch (error) {
        console.error('Failed to load user:', error);
        navigate('/login');
      } finally {
        setLoading(false);
      }
    }

    loadUser();
  }, [isAuthenticated, navigate]);

  if (loading) {
    return <div>Loading...</div>;
  }

  return null;
}

function AuthWrapper() {
  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  useEffect(() => {
    if (accounts.length > 0) {
      instance
        .acquireTokenSilent({
          scopes: loginRequest.scopes,
          account: accounts[0],
        })
        .then((response) => {
          setAuthToken(response.accessToken);
        })
        .catch((error) => {
          if (error instanceof InteractionRequiredAuthError) {
            instance.acquireTokenPopup(loginRequest);
          }
        });
    }
  }, [accounts, instance, isAuthenticated]);

  return null;
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = mockAuthEnabled ? !!sessionStorage.getItem('mock_user') : useIsAuthenticated();

  if (!isAuthenticated) {
    return <Navigate to="/login" />;
  }

  return <Layout>{children}</Layout>;
}

const mockAuthEnabled = import.meta.env.VITE_MOCK_AUTH === 'true';

function AppRoutes() {
  const loginElement = mockAuthEnabled ? <MockAuthPage /> : <LoginPage />;

  return (
    <Routes>
      <Route path="/login" element={loginElement} />
      <Route path="/" element={<RoleRedirect />} />
      <Route
        path="/passport"
        element={
          <ProtectedRoute>
            <PassportPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/cohort"
        element={
          <ProtectedRoute>
            <CohortPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/cohort/:architectId"
        element={
          <ProtectedRoute>
            <ArchitectPassportPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/users"
        element={
          <ProtectedRoute>
            <AdminUsersPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/catalog"
        element={
          <ProtectedRoute>
            <AdminCatalogPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/catalog/:stampId"
        element={
          <ProtectedRoute>
            <AdminStampEditPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default function App() {
  if (mockAuthEnabled) {
    return (
      <Router>
        <AuthWrapper />
        <AppRoutes />
      </Router>
    );
  }

  return (
    <Router>
      <MsalAuthenticationTemplate interactionType={InteractionType.Redirect} authenticationRequest={loginRequest} errorComponent={() => <LoginPage />}>
        <AuthWrapper />
        <AppRoutes />
      </MsalAuthenticationTemplate>
    </Router>
  );
}
