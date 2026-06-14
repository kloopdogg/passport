import { useState, useEffect, type CSSProperties } from 'react';
import { useNavigate } from 'react-router-dom';
import { listArchitects } from '../api/client';
import type { ArchitectSummary, TierInfo } from '../types';
import { tierColorVar } from '../lib/tiers';

function TierMini({ tier }: { tier: TierInfo }) {
  return (
    <div className="tier-mini" style={{ '--tier-c': tierColorVar(tier.tier) } as CSSProperties}>
      <span className="tier-mini__num">{tier.tier}</span>
      <span className="tier-mini__name">{tier.name}</span>
    </div>
  );
}

export function CohortPage() {
  const navigate = useNavigate();
  const [architects, setArchitects] = useState<ArchitectSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listArchitects()
      .then(setArchitects)
      .catch(() => setError('Failed to load cohort.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="spinner">Loading cohort…</div>;
  if (error) return <div className="alert alert--error">{error}</div>;

  return (
    <div>
      <div className="page__header">
        <span className="eyebrow">Manager</span>
        <h1>Your Cohort</h1>
      </div>

      {architects.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state__seal" aria-hidden="true">✦</div>
          <div className="empty-state__title">No architects assigned yet</div>
          <div className="empty-state__body">
            Ask an admin to assign architects to your cohort.
          </div>
        </div>
      ) : (
        <div className="card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Architect</th>
                <th>Tier</th>
                <th>Stamps</th>
              </tr>
            </thead>
            <tbody>
              {architects.map((arch) => (
                <tr
                  key={arch.id}
                  className="data-table__row--clickable"
                  onClick={() => navigate(`/cohort/${arch.id}`)}
                >
                  <td>
                    <div className="table-name">{arch.display_name}</div>
                    <div className="table-meta">{arch.email}</div>
                  </td>
                  <td>
                    <TierMini tier={arch.tier} />
                  </td>
                  <td>
                    <span className="table-count">{arch.active_stamp_count}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
