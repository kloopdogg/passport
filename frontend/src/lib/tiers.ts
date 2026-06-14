// The Explorer tier ladder — mirrors the backend constants in app/tiers.py.
// The API returns only the current + next tier, so the full ladder lives here
// to render the complete travel-route progress (all milestone markers).

export interface TierStep {
  tier: number;
  name: string;
  min_stamps: number;
}

export const TIERS: TierStep[] = [
  { tier: 1, name: 'Newcomer', min_stamps: 0 },
  { tier: 2, name: 'Traveler', min_stamps: 1 },
  { tier: 3, name: 'Explorer', min_stamps: 5 },
  { tier: 4, name: 'Adventurer', min_stamps: 10 },
  { tier: 5, name: 'Pathfinder', min_stamps: 20 },
  { tier: 6, name: 'Architect', min_stamps: 35 },
];

export const MAX_TIER = TIERS[TIERS.length - 1].tier;

// CSS custom property holding each tier's ink color (defined in tokens.css).
export function tierColorVar(tier: number): string {
  return `var(--tier-${tier})`;
}
