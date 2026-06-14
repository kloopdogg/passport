import { Link } from 'react-router-dom';
import { Card } from '../components/ui';

export function NotFoundPage() {
  return (
    <div className="auth-screen">
      <Card raised className="auth-card">
        <div className="brand__seal" aria-hidden="true" style={{ margin: '0 auto 1rem' }}>?</div>
        <span className="eyebrow">404 · Off the map</span>
        <h1>This page isn't on the route</h1>
        <p className="muted" style={{ margin: '0.4rem 0 1.25rem' }}>
          The page you're looking for doesn't exist.
        </p>
        <Link to="/" className="btn btn--primary">
          Back to base camp
        </Link>
      </Card>
    </div>
  );
}
