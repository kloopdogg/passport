import type { CSSProperties, ReactNode } from 'react';

interface BadgeProps {
  /** Drives the badge's ink color via the --badge-color custom property. */
  color?: string;
  className?: string;
  style?: CSSProperties;
  children: ReactNode;
}

export function Badge({ color, className = '', style, children }: BadgeProps) {
  const css = color ? ({ '--badge-color': color, ...style } as CSSProperties) : style;
  return (
    <span className={`badge ${className}`.trim()} style={css}>
      {children}
    </span>
  );
}
