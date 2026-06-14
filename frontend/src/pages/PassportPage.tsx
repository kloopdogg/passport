import { useState, useEffect } from 'react';
import { getOwnPassport, downloadPassportCard } from '../api/client';
import type { PassportData } from '../types';
import { Button } from '../components/ui';
import { TierCrest, RouteProgress, StampMedallion } from '../components/PassportView';

export function PassportPage() {
  const [passport, setPassport] = useState<PassportData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        setPassport(await getOwnPassport());
      } catch {
        setError('Failed to load passport. Please try again.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  async function handleDownloadCard() {
    setDownloading(true);
    setDownloadError(null);
    try {
      const blob = await downloadPassportCard();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'passport-card.png';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch {
      setDownloadError('Failed to generate card. Please try again.');
    } finally {
      setDownloading(false);
    }
  }

  if (loading) {
    return <div className="spinner">Loading passport…</div>;
  }
  if (error) {
    return <div className="alert alert--error">{error}</div>;
  }
  if (!passport) return null;

  const { tier, active_stamp_count: stampCount, awards } = passport;

  return (
    <div>
      <div className="page__header">
        <span className="eyebrow">Your travel record</span>
        <h1>My Passport</h1>
      </div>

      <section className="card card--raised" style={{ marginBottom: '2rem' }}>
        <TierCrest tier={tier} stampCount={stampCount} />
        <RouteProgress tier={tier} stampCount={stampCount} />
        <div style={{ marginTop: '1.75rem' }}>
          <Button onClick={handleDownloadCard} disabled={downloading}>
            {downloading ? 'Generating…' : '⬇  Download Passport Card'}
          </Button>
          {downloadError && (
            <div className="alert alert--error" style={{ marginTop: '0.75rem' }}>
              {downloadError}
            </div>
          )}
        </div>
      </section>

      {awards.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state__seal" aria-hidden="true">✦</div>
          <div className="empty-state__title">Your passport is ready for its first stamp</div>
          <div className="empty-state__body">
            As you grow your skills, your manager will award stamps — each one a destination on your
            journey.
          </div>
        </div>
      ) : (
        <div className="stamp-grid">
          {awards.map((award, i) => (
            <StampMedallion key={award.id} award={award} index={i} />
          ))}
        </div>
      )}
    </div>
  );
}
