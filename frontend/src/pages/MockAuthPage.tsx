import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { setAuthToken } from '../api/client';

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

export function MockAuthPage() {
  const navigate = useNavigate();
  const [selectedRole, setSelectedRole] = useState<'architect' | 'manager' | 'admin'>('architect');

  function handleLogin() {
    const mockToken = `mock-token-${selectedRole}`;
    setAuthToken(mockToken);

    const user = mockUsers[selectedRole];
    sessionStorage.setItem('mock_user', JSON.stringify(user));

    navigate('/');
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '400px', margin: '4rem auto', textAlign: 'center' }}>
      <h1>Mock Auth (Dev Mode)</h1>
      <p style={{ color: '#666', marginBottom: '2rem' }}>
        Select a role to test the UI without Entra ID
      </p>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginBottom: '2rem' }}>
        {(Object.keys(mockUsers) as Array<'architect' | 'manager' | 'admin'>).map((role) => (
          <label key={role} style={{ display: 'flex', gap: '0.5rem', cursor: 'pointer' }}>
            <input
              type="radio"
              name="role"
              value={role}
              checked={selectedRole === role}
              onChange={(e) => setSelectedRole(e.target.value as 'architect' | 'manager' | 'admin')}
            />
            <span>
              <strong>{role.charAt(0).toUpperCase() + role.slice(1)}</strong>
              <div style={{ fontSize: '0.85em', color: '#666' }}>
                {mockUsers[role].display_name}
              </div>
            </span>
          </label>
        ))}
      </div>

      <button
        onClick={handleLogin}
        style={{
          padding: '0.75rem 1.5rem',
          fontSize: '1rem',
          cursor: 'pointer',
          backgroundColor: '#0066cc',
          color: 'white',
          border: 'none',
          borderRadius: '4px',
        }}
      >
        Login
      </button>
    </div>
  );
}
