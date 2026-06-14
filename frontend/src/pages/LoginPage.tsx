import { useEffect } from 'react';
import { useMsal } from '@azure/msal-react';
import { loginRequest } from '../auth/msalConfig';

export function LoginPage() {
  const { instance } = useMsal();

  useEffect(() => {
    instance.loginPopup(loginRequest);
  }, [instance]);

  return (
    <div style={{ padding: '2rem', textAlign: 'center' }}>
      <h1>Redirecting to login...</h1>
    </div>
  );
}
