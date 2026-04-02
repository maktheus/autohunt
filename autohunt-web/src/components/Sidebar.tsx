import React from 'react';
import {
  LayoutDashboard,
  Briefcase,
  FileCheck,
  Settings,
  Search,
  RefreshCw,
  AlertCircle
} from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { scraperApi } from '../api/client';

export function Sidebar() {
  const { data: scraperData } = useQuery({
    queryKey: ['scraperStatus'],
    queryFn: () => scraperApi.status(),
    refetchInterval: 30000,
  });

  const scrapers = scraperData?.data.scrapers || [];
  const allOk = scrapers.every(s => s.health === 'ok');

  return (
    <aside className="app-sidebar">
      <div className="flex items-center gap-3 px-6 h-16 border-b border-white/5">
        <div className="w-8 h-8 rounded-lg bg-accent flex items-center justify-center shadow-lg shadow-accent/20">
          <Search size={18} className="text-white" />
        </div>
        <span className="font-bold text-lg tracking-tight">AutoHunt</span>
      </div>

      <nav className="flex-1 px-3 py-6 space-y-1">
        <SidebarLink to="/dashboard" icon={<LayoutDashboard size={18} />} label="Dashboard" />
        <SidebarLink to="/jobs" icon={<Briefcase size={18} />} label="Vagas" />
        <SidebarLink to="/applications" icon={<FileCheck size={18} />} label="Candidaturas" />
        <SidebarLink to="/settings" icon={<Settings size={18} />} label="Configurações" />
      </nav>

      <div className="p-4 border-t border-white/5 space-y-4">
        <div className="px-2">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold text-muted tracking-wider uppercase">Scrapers</span>
            {!allOk && <AlertCircle size={14} className="text-danger animate-pulse" />}
          </div>
          <div className="space-y-2">
            {scrapers.map(s => (
              <div key={s.source} className="flex items-center justify-between group">
                <span className="text-sm text-secondary">{s.display_name}</span>
                <div className={`w-1.5 h-1.5 rounded-full ${s.health === 'ok' ? 'bg-success' : 'bg-danger'}`} />
              </div>
            ))}
            {scrapers.length === 0 && (
              <span className="text-xs text-muted">Carregando status...</span>
            )}
          </div>
        </div>

        <button
          onClick={() => window.location.reload()}
          className="flex items-center gap-2 w-full px-3 py-2 text-sm text-muted hover:text-primary transition-colors group"
        >
          <RefreshCw size={14} className="group-hover:rotate-180 transition-transform duration-500" />
          <span>Sincronizar agora</span>
        </button>
      </div>
    </aside>
  );
}

function SidebarLink({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) => `
        flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-all
        ${isActive
          ? 'bg-accent/10 text-accent font-medium shadow-sm shadow-accent/5'
          : 'text-muted hover:text-secondary hover:bg-white/5'}
      `}
    >
      {icon}
      <span>{label}</span>
    </NavLink>
  );
}
