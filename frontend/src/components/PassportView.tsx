import { useState, type CSSProperties } from 'react';
import { stampImageUrl } from '../api/client';
import type { AwardInPassport, TierInfo } from '../types';
import { TIERS, MAX_TIER, tierColorVar } from '../lib/tiers';
import { Badge, Button } from './ui';

export function stampRotation(awardId: string): number {
  const hex = awardId.replace(/-/g, '').slice(0, 8);
  const n = parseInt(hex, 16);
  return (n % 17) - 8;
}

export function formatStampDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d
    .toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
    .toUpperCase();
}

export function TierCrest({ tier, stampCount }: { tier: TierInfo; stampCount: number }) {
  const isSummit = tier.tier >= MAX_TIER;
  const crestStyle = { '--crest-color': tierColorVar(tier.tier) } as CSSProperties;
  return (
    <div className="tier-crest">
      <div
        className={`crest-medallion${isSummit ? ' is-summit' : ''}`}
        style={crestStyle}
        aria-hidden="true"
      >
        {tier.tier}
      </div>
      <div>
        <div className="eyebrow">Explorer Tier {tier.tier}</div>
        <div className="tier-crest__name">{tier.name}</div>
        <div className="tier-crest__meta">
          {stampCount} stamp{stampCount !== 1 ? 's' : ''} collected
        </div>
      </div>
    </div>
  );
}

export function RouteProgress({ tier, stampCount }: { tier: TierInfo; stampCount: number }) {
  const idx = TIERS.findIndex((t) => t.tier === tier.tier);
  const next = tier.next_tier;

  let segment = 1;
  if (next) {
    const span = next.min_stamps - tier.min_stamps;
    segment = span > 0 ? Math.min(1, Math.max(0, (stampCount - tier.min_stamps) / span)) : 1;
  }
  const fraction = (idx + (next ? segment : 0)) / (TIERS.length - 1);
  const remaining = next ? next.min_stamps - stampCount : 0;

  return (
    <div className="route">
      <div className="route__head">
        {next ? (
          <>
            <span className="route__label">
              Next stop: <strong>{next.name}</strong>
            </span>
            <span className="route__remaining">
              {remaining} stamp{remaining !== 1 ? 's' : ''} to go
            </span>
          </>
        ) : (
          <span className="route__label">
            <strong>Journey complete</strong> — every tier earned
          </span>
        )}
      </div>

      <div className="route-track">
        <div
          className="route-track__progress"
          style={{ width: `calc((100% - 2 * var(--route-inset)) * ${fraction})` }}
        />
        {TIERS.map((step) => {
          const reached = tier.tier >= step.tier;
          const current = tier.tier === step.tier;
          const cls = ['milestone', reached ? 'is-reached' : '', current ? 'is-current' : '']
            .filter(Boolean)
            .join(' ');
          return (
            <div
              key={step.tier}
              className={cls}
              style={{ '--tier-c': tierColorVar(step.tier) } as CSSProperties}
            >
              {current && <span className="milestone__pin" aria-hidden="true">📍</span>}
              <span className="milestone__dot" />
              <span className="milestone__label">
                {step.name}
                <span className="milestone__thresh"> · {step.min_stamps}</span>
              </span>
            </div>
          );
        })}
      </div>

      {!next && (
        <div className="summit-note">
          <span aria-hidden="true">⛰</span> Summit reached — Architect tier
        </div>
      )}
    </div>
  );
}

export function StampMedallion({
  award,
  index,
  onRevoke,
}: {
  award: AwardInPassport;
  index: number;
  onRevoke?: () => void;
}) {
  const [imgError, setImgError] = useState(false);
  const color = award.stamp.color_hex_override || award.stamp.category.color_hex;

  const style = {
    '--stamp-c': color,
    '--rest-rot': `${stampRotation(award.id)}deg`,
    '--press-delay': `${Math.min(index * 0.08, 0.8)}s`,
  } as CSSProperties;

  const date = formatStampDate(award.awarded_at);

  return (
    <div
      className="stamp"
      style={style}
      title={`${award.stamp.title}\nCategory: ${award.stamp.category.name}\nAwarded: ${date}\nVerifier: ${award.verifier}${
        award.notes ? `\nNotes: ${award.notes}` : ''
      }`}
    >
      <div className="stamp__art">
        {!imgError ? (
          <img
            className="stamp__img"
            src={stampImageUrl(award.stamp.id)}
            alt={award.stamp.title}
            onError={() => setImgError(true)}
          />
        ) : (
          <div className="stamp__fallback">{award.stamp.title.charAt(0).toUpperCase()}</div>
        )}
      </div>
      <div className="stamp__title">{award.stamp.title}</div>
      <Badge className="stamp__cat">{award.stamp.category.name}</Badge>
      {onRevoke && (
        <Button
          variant="danger"
          size="sm"
          onClick={onRevoke}
          style={{ marginTop: '0.35rem' }}
        >
          Revoke
        </Button>
      )}
    </div>
  );
}
