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
import { PassportPage } from './pages/PassportPage';
import { CohortPage } from './pages/CohortPage';
import { AdminUsersPage } from './pages/AdminUsersPage';
import { NotFoundPage } from './pages/NotFoundPage';

function RoleRedirect() {
  const isAuthenticated = useIsAuthenticated();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    async function loadUser() {
      try {
        const data = await getMe();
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
  const isAuthenticated = useIsAuthenticated();

  if (!isAuthenticated) {
    return <Navigate to="/login" />;
  }

  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <Router>
      <MsalAuthenticationTemplate interactionType={InteractionType.Redirect} authenticationRequest={loginRequest} errorComponent={() => <LoginPage />}>
        <AuthWrapper />
        <Routes>
          <Route path="/login" element={<LoginPage />} />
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
                <div>Architect Passport (Phase 9)</div>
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
                <div>Admin Catalog (Phase 10)</div>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/catalog/:stampId"
            element={
              <ProtectedRoute>
                <div>Edit Stamp (Phase 10)</div>
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </MsalAuthenticationTemplate>
    </Router>
  );
}
