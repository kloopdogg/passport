import { NavLink, useNavigate } from 'react-router-dom';
import { useMsal } from '@azure/msal-react';
import { useEffect, useState } from 'react';
import { getMe, clearAuthToken } from '../api/client';
import type { User } from '../types';
import { Button, ThemeToggle } from './ui';

const mockAuthEnabled = import.meta.env.VITE_MOCK_AUTH === 'true';

const NAV_LINKS: Record<User['role'], { to: string; label: string }[]> = {
  architect: [{ to: '/passport', label: 'My Passport' }],
  manager: [{ to: '/cohort', label: 'Cohort' }],
  admin: [
    { to: '/admin/users', label: 'Users' },
    { to: '/admin/catalog', label: 'Catalog' },
  ],
};

export function Nav() {
  const { accounts, instance } = useMsal();
  const navigate = useNavigate();
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    if (mockAuthEnabled) {
      const mockUserStr = sessionStorage.getItem('mock_user');
      if (mockUserStr) setUser(JSON.parse(mockUserStr));
    } else if (accounts.length > 0) {
      loadUser();
    }
  }, [accounts]);

  async function loadUser() {
    try {
      setUser(await getMe());
    } catch (error) {
      console.error('Failed to load user:', error);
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

  const links = user ? NAV_LINKS[user.role] : [];

  return (
    <header className="app-header">
      <NavLink to="/" className="brand" aria-label="Passport home">
        <span className="brand__seal" aria-hidden="true">✦</span>
        <span>
          <span className="brand__name">Passport</span>
          <span className="brand__sub">Field Guide</span>
        </span>
      </NavLink>

      {links.length > 0 && (
        <nav className="app-nav">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) => `nav-link${isActive ? ' is-active' : ''}`}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
      )}

      <div className="header-tools" style={links.length === 0 ? { marginLeft: 'auto' } : undefined}>
        {user && (
          <div className="user-chip">
            <span className="user-chip__name">{user.display_name}</span>
            <span className="user-chip__role">{user.role}</span>
          </div>
        )}
        <ThemeToggle />
        {user && (
          <Button variant="ghost" size="sm" onClick={handleLogout}>
            Sign out
          </Button>
        )}
      </div>
    </header>
  );
}
