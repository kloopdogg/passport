import { Link, useNavigate } from 'react-router-dom';
import { useMsal } from '@azure/msal-react';
import { useEffect, useState } from 'react';
import { getMe, clearAuthToken } from '../api/client';
import type { User } from '../types';

const mockAuthEnabled = import.meta.env.VITE_MOCK_AUTH === 'true';

export function Nav() {
  const { accounts, instance } = useMsal();
  const navigate = useNavigate();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (mockAuthEnabled) {
      const mockUserStr = sessionStorage.getItem('mock_user');
      if (mockUserStr) {
        setUser(JSON.parse(mockUserStr));
      }
      setLoading(false);
    } else {
      if (accounts.length > 0) {
        loadUser();
      } else {
        setLoading(false);
      }
    }
  }, [accounts]);

  async function loadUser() {
    try {
      const data = await getMe();
      setUser(data);
    } catch (error) {
      console.error('Failed to load user:', error);
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    clearAuthToken();
    if (mockAuthEnabled) {
      sessionStorage.removeItem('mock_user');
      navigate('/login');
    } else {
      instance.logoutPopup();
    }
  }

  if (loading) {
    return <nav style={navStyle}>Loading...</nav>;
  }

  return (
    <nav style={navStyle}>
      <h2>Passport</h2>

      {user && (
        <div style={{ marginBottom: '2rem' }}>
          <div style={{ marginBottom: '0.5rem' }}>
            <strong>{user.display_name}</strong>
            <div style={{ fontSize: '0.85em', color: '#666' }}>{user.role}</div>
          </div>
        </div>
      )}

      <ul style={{ listStyle: 'none', padding: 0 }}>
        {user?.role === 'architect' && (
          <li>
            <Link to="/passport">My Passport</Link>
          </li>
        )}
        {user?.role === 'manager' && (
          <li>
            <Link to="/cohort">Cohort</Link>
          </li>
        )}
        {user?.role === 'admin' && (
          <>
            <li>
              <Link to="/admin/users">Users</Link>
            </li>
            <li>
              <Link to="/admin/catalog">Catalog</Link>
            </li>
          </>
        )}
      </ul>

      {user && (
        <button
          onClick={handleLogout}
          style={{
            marginTop: '2rem',
            padding: '0.5rem 1rem',
            width: '100%',
            cursor: 'pointer',
          }}
        >
          Logout
        </button>
      )}
    </nav>
  );
}

const navStyle: React.CSSProperties = {
  width: '200px',
  backgroundColor: '#f5f5f5',
  padding: '1rem',
  borderRight: '1px solid #ddd',
  display: 'flex',
  flexDirection: 'column',
};
