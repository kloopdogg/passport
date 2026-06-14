import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { setAuthToken } from '../api/client';
import { Button, Card, ThemeToggle } from '../components/ui';

const mockUsers = {
  architect: {
    id: 'mock-architect-1',
    email: 'architect@test.local',
    display_name: 'Test Architect',
    role: 'architect' as const,
    manager_id: 'mock-manager-1',
    is_active: true,
  },
  manager: {
    id: 'mock-manager-1',
    email: 'manager@test.local',
    display_name: 'Test Manager',
    role: 'manager' as const,
    manager_id: null,
    is_active: true,
  },
  admin: {
    id: 'mock-admin-1',
    email: 'admin@test.local',
    display_name: 'Test Admin',
    role: 'admin' as const,
    manager_id: null,
    is_active: true,
  },
};

type Role = keyof typeof mockUsers;

export function MockAuthPage() {
  const navigate = useNavigate();
  const [selectedRole, setSelectedRole] = useState<Role>('architect');

  function handleLogin() {
    setAuthToken(`mock-token-${selectedRole}`);
    sessionStorage.setItem('mock_user', JSON.stringify(mockUsers[selectedRole]));
    navigate('/');
  }

  return (
    <div className="auth-screen">
      <Card raised className="auth-card">
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '0.5rem' }}>
          <ThemeToggle />
        </div>
        <div className="brand__seal" aria-hidden="true" style={{ margin: '0 auto 1rem' }}>✦</div>
        <span className="eyebrow">Dev mode</span>
        <h1>Choose your traveler</h1>
        <p className="muted" style={{ marginTop: '0.4rem' }}>
          Select a role to explore the UI without Entra ID.
        </p>

        <div className="role-options">
          {(Object.keys(mockUsers) as Role[]).map((role) => (
            <label
              key={role}
              className={`role-option${selectedRole === role ? ' is-selected' : ''}`}
            >
              <input
                type="radio"
                name="role"
                value={role}
                checked={selectedRole === role}
                onChange={() => setSelectedRole(role)}
              />
              <span>
                <strong style={{ color: 'var(--text-h)' }}>
                  {role.charAt(0).toUpperCase() + role.slice(1)}
                </strong>
                <div className="muted" style={{ fontSize: 'var(--fs-sm)' }}>
                  {mockUsers[role].display_name}
                </div>
              </span>
            </label>
          ))}
        </div>

        <Button onClick={handleLogin} style={{ width: '100%' }}>
          Enter
        </Button>
      </Card>
    </div>
  );
}
