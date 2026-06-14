import { type ReactNode } from 'react';
import { Nav } from './Nav';

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  return (
    <div className="app-shell">
      <Nav />
      <main className="page">{children}</main>
      <footer className="app-footer">
        <span>Passport · Field Guide for Architects</span>
        <span>Collect your stamps · Chart your growth</span>
      </footer>
    </div>
  );
}
