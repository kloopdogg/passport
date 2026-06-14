import { useEffect } from 'react';
import { useMsal } from '@azure/msal-react';
import { loginRequest } from '../auth/msalConfig';
import { Card } from '../components/ui';

export function LoginPage() {
  const { instance } = useMsal();

  useEffect(() => {
    instance.loginPopup(loginRequest);
  }, [instance]);

  return (
    <div className="auth-screen">
      <Card raised className="auth-card">
        <div className="brand__seal" aria-hidden="true" style={{ margin: '0 auto 1rem' }}>✦</div>
        <span className="eyebrow">Passport</span>
        <h1>Checking your credentials…</h1>
        <p className="muted" style={{ marginTop: '0.4rem' }}>
          Redirecting you to Microsoft sign-in.
        </p>
      </Card>
    </div>
  );
}
