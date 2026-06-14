import { useState, useEffect, type FormEvent } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  getArchitectPassport,
  awardStamp,
  revokeStamp,
  listPublicStamps,
} from '../api/client';
import type { PassportData, StampPublic } from '../types';
import { Button, Modal, Field, Input, Textarea, Select } from '../components/ui';
import { TierCrest, RouteProgress, StampMedallion } from '../components/PassportView';

type Feedback = { type: 'success' | 'error'; msg: string };

export function ArchitectPassportPage() {
  const { architectId } = useParams<{ architectId: string }>();
  const navigate = useNavigate();

  const [passport, setPassport] = useState<PassportData | null>(null);
  const [availableStamps, setAvailableStamps] = useState<StampPublic[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Award form
  const [selectedStampId, setSelectedStampId] = useState('');
  const [verifier, setVerifier] = useState('');
  const [notes, setNotes] = useState('');
  const [awarding, setAwarding] = useState(false);
  const [awardFeedback, setAwardFeedback] = useState<Feedback | null>(null);

  // Revoke modal
  const [revokeAwardId, setRevokeAwardId] = useState<string | null>(null);
  const [revokeReason, setRevokeReason] = useState('');
  const [revoking, setRevoking] = useState(false);
  const [revokeFeedback, setRevokeFeedback] = useState<Feedback | null>(null);

  async function loadPassport() {
    if (!architectId) return;
    const data = await getArchitectPassport(architectId);
    setPassport(data);
  }

  useEffect(() => {
    if (!architectId) return;
    setLoading(true);
    Promise.all([getArchitectPassport(architectId), listPublicStamps()])
      .then(([passportData, stampsData]) => {
        setPassport(passportData);
        setAvailableStamps(stampsData);
      })
      .catch(() => setError('Failed to load passport.'))
      .finally(() => setLoading(false));
  }, [architectId]);

  async function handleAward(e: FormEvent) {
    e.preventDefault();
    if (!architectId || !selectedStampId || !verifier.trim()) return;
    setAwarding(true);
    setAwardFeedback(null);
    try {
      await awardStamp({
        architect_id: architectId,
        stamp_id: selectedStampId,
        verifier: verifier.trim(),
        notes: notes.trim() || undefined,
      });
      setAwardFeedback({ type: 'success', msg: 'Stamp awarded successfully.' });
      setSelectedStampId('');
      setVerifier('');
      setNotes('');
      await loadPassport();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to award stamp.';
      setAwardFeedback({ type: 'error', msg });
    } finally {
      setAwarding(false);
    }
  }

  async function handleRevoke() {
    if (!revokeAwardId || !revokeReason.trim()) return;
    setRevoking(true);
    try {
      await revokeStamp(revokeAwardId, { reason: revokeReason.trim() });
      setRevokeFeedback({ type: 'success', msg: 'Stamp revoked.' });
      setRevokeAwardId(null);
      setRevokeReason('');
      await loadPassport();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to revoke stamp.';
      setRevokeFeedback({ type: 'error', msg });
    } finally {
      setRevoking(false);
    }
  }

  function openRevokeModal(awardId: string) {
    setRevokeFeedback(null);
    setRevokeReason('');
    setRevokeAwardId(awardId);
  }

  function closeRevokeModal() {
    setRevokeAwardId(null);
    setRevokeReason('');
  }

  if (loading) return <div className="spinner">Loading passport…</div>;
  if (error) return <div className="alert alert--error">{error}</div>;
  if (!passport) return null;

  const { architect, tier, active_stamp_count: stampCount, awards } = passport;

  // Group available stamps by category for the select optgroups
  const stampsByCategory = availableStamps.reduce<Record<string, StampPublic[]>>((acc, s) => {
    const key = s.category.name;
    if (!acc[key]) acc[key] = [];
    acc[key].push(s);
    return acc;
  }, {});

  return (
    <div>
      <button className="back-link" onClick={() => navigate('/cohort')}>
        ← Cohort
      </button>

      <div className="page__header">
        <span className="eyebrow">Passport</span>
        <h1>{architect.display_name}</h1>
        <p style={{ color: 'var(--text-muted)', margin: '0.25rem 0 0', fontSize: 'var(--fs-sm)' }}>
          {architect.email}
        </p>
      </div>

      <section className="card card--raised" style={{ marginBottom: '1.75rem' }}>
        <TierCrest tier={tier} stampCount={stampCount} />
        <RouteProgress tier={tier} stampCount={stampCount} />
      </section>

      <section className="card card--raised" style={{ marginBottom: '1.75rem' }}>
        <h2 style={{ margin: '0 0 1rem', fontSize: 'var(--fs-lg)' }}>Award a stamp</h2>
        <form
          onSubmit={handleAward}
          style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}
        >
          <Field label="Stamp">
            <Select
              value={selectedStampId}
              onChange={(e) => setSelectedStampId(e.target.value)}
              required
            >
              <option value="">Select a stamp…</option>
              {Object.entries(stampsByCategory).map(([cat, catStamps]) => (
                <optgroup key={cat} label={cat}>
                  {catStamps.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.title}
                    </option>
                  ))}
                </optgroup>
              ))}
            </Select>
          </Field>
          <Field label="Verifier">
            <Input
              placeholder="Name of person who confirmed this"
              value={verifier}
              onChange={(e) => setVerifier(e.target.value)}
              required
            />
          </Field>
          <Field label="Notes (optional)">
            <Textarea
              placeholder="Any additional context…"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={2}
            />
          </Field>
          <div>
            <Button
              type="submit"
              disabled={awarding || !selectedStampId || !verifier.trim()}
            >
              {awarding ? 'Awarding…' : 'Award stamp'}
            </Button>
          </div>
          {awardFeedback && (
            <div className={`alert alert--${awardFeedback.type === 'success' ? 'success' : 'error'}`}>
              {awardFeedback.msg}
            </div>
          )}
        </form>
      </section>

      {revokeFeedback && (
        <div
          className={`alert alert--${revokeFeedback.type === 'success' ? 'success' : 'error'}`}
          style={{ marginBottom: '1rem' }}
        >
          {revokeFeedback.msg}
        </div>
      )}

      {awards.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state__seal" aria-hidden="true">✦</div>
          <div className="empty-state__title">No stamps yet</div>
          <div className="empty-state__body">
            Use the panel above to award {architect.display_name}'s first stamp.
          </div>
        </div>
      ) : (
        <div className="stamp-grid">
          {awards.map((award, i) => (
            <StampMedallion
              key={award.id}
              award={award}
              index={i}
              onRevoke={() => openRevokeModal(award.id)}
            />
          ))}
        </div>
      )}

      <Modal
        open={revokeAwardId !== null}
        title="Revoke stamp"
        onClose={closeRevokeModal}
        actions={
          <>
            <Button variant="ghost" onClick={closeRevokeModal}>
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={handleRevoke}
              disabled={revoking || !revokeReason.trim()}
            >
              {revoking ? 'Revoking…' : 'Revoke'}
            </Button>
          </>
        }
      >
        <p
          style={{
            margin: '0 0 0.85rem',
            color: 'var(--text-muted)',
            fontSize: 'var(--fs-sm)',
          }}
        >
          This removes the stamp from the architect's active passport. The original award record is
          preserved for audit history.
        </p>
        <Field label="Reason (required)">
          <Textarea
            placeholder="Why is this stamp being revoked?"
            value={revokeReason}
            onChange={(e) => setRevokeReason(e.target.value)}
            rows={3}
            required
            autoFocus
          />
        </Field>
      </Modal>
    </div>
  );
}
