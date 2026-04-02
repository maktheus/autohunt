import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { jobsApi } from '../api/client';
import { useAppStore } from '../store/useAppStore';
import { 
  Card, 
  Badge, 
  ScoreBadge, 
  Spinner, 
  EmptyState, 
  Button
} from '../components/ui';
import { 
  Search, 
  Filter, 
  Globe, 
  MapPin, 
  Clock,
  ChevronRight
} from 'lucide-react';
import { Link } from 'react-router-dom';

export function JobBoard() {
  const { filters, setFilters } = useAppStore();
  const [search, setSearch] = useState('');
  const queryClient = useQueryClient();

  const { data: jobsQuery, isLoading } = useQuery({
    queryKey: ['jobs', filters],
    queryFn: () => jobsApi.list({
      status: filters.status === 'all' ? undefined : filters.status,
      min_score: filters.minScore || undefined,
      limit: 50
    }),
  });

  const jobs = jobsQuery?.data.items || [];

  return (
    <div className="h-screen flex flex-col animate-fade">
      <header className="p-6 border-b border-white/5 flex items-center justify-between bg-surface/50 backdrop-blur">
        <div className="flex items-center gap-6">
          <h1 className="text-2xl font-bold">Banco de Vagas</h1>
          <div className="flex bg-elevated rounded-lg p-1 border border-white/5">
            <StatusTab active={filters.status === 'new'} label="Novas" onClick={() => setFilters({ status: 'new' })} />
            <StatusTab active={filters.status === 'reviewed'} label="Revisadas" onClick={() => setFilters({ status: 'reviewed' })} />
            <StatusTab active={filters.status === 'applied'} label="Aplicadas" onClick={() => setFilters({ status: 'applied' })} />
            <StatusTab active={filters.status === 'rejected'} label="Rejeitadas" onClick={() => setFilters({ status: 'rejected' })} />
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
            <input
              type="text"
              placeholder="Buscar por empresa ou cargo..."
              className="pl-10 pr-4 py-2 bg-elevated border border-white/5 rounded-lg text-sm focus:ring-2 focus:ring-accent outline-none w-64"
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>
          <Button variant="ghost" size="sm" onClick={() => queryClient.invalidateQueries({ queryKey: ['jobs'] })}>
            <Filter size={16} />
          </Button>
        </div>
      </header>

      <div className="flex-1 overflow-auto p-8">
        <div className="max-w-6xl mx-auto">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center h-64 gap-4">
              <Spinner size={40} />
              <p className="text-muted animate-pulse">Consultando base de dados...</p>
            </div>
          ) : jobs.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {jobs
                .filter(j => j.title.toLowerCase().includes(search.toLowerCase()) || j.company.toLowerCase().includes(search.toLowerCase()))
                .map(job => (
                <JobCard key={job.id} job={job} />
              ))}
            </div>
          ) : (
            <EmptyState 
              title="Nenhuma vaga encontrada" 
              description="Tente mudar os filtros ou disparar um novo scrape." 
            />
          )}
        </div>
      </div>
    </div>
  );
}

function StatusTab({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`px-4 py-1.5 rounded-md text-xs font-semibold transition-all ${active ? 'bg-accent text-white shadow-sm shadow-accent/20' : 'text-muted hover:text-secondary'}`}
    >
      {label}
    </button>
  );
}

function JobCard({ job }: { job: any }) {
  return (
    <Card hoverable className="p-5 flex flex-col group relative overflow-hidden">
      <Link to={`/jobs/${job.id}`} className="absolute inset-0 z-0" />
      
      <div className="flex justify-between items-start mb-4 relative z-10">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-lg bg-elevated border border-white/10 flex items-center justify-center font-bold text-lg text-accent">
            {job.company.substring(0, 2).toUpperCase()}
          </div>
          <div>
            <h3 className="font-bold text-primary leading-tight group-hover:text-accent transition-colors">{job.title}</h3>
            <p className="text-sm text-muted mt-0.5">{job.company}</p>
          </div>
        </div>
        <ScoreBadge score={job.score} />
      </div>

      <div className="flex flex-wrap gap-2 mb-4 relative z-10">
        <Badge variant="outline" className="text-[10px] bg-white/5">
          <MapPin size={10} className="mr-1" /> {job.location || 'Brasil'}
        </Badge>
        <Badge variant="outline" className="text-[10px] bg-white/5">
          {job.remote ? <><Globe size={10} className="mr-1" /> Remoto</> : 'Presencial'}
        </Badge>
        <Badge variant="outline" className="text-[10px] bg-accent/10 text-accent border-accent/20 uppercase tracking-widest font-bold">
          {job.source}
        </Badge>
      </div>

      <div className="mt-auto flex items-center justify-between pt-4 border-t border-white/5 relative z-10">
        <span className="text-[11px] text-muted flex items-center gap-1">
          <Clock size={10} /> {new Date(job.created_at).toLocaleDateString()}
        </span>
        <div className="flex items-center gap-1 text-accent text-xs font-semibold">
          Ver detalhes <ChevronRight size={14} />
        </div>
      </div>

      <div className="absolute -bottom-4 -right-4 w-16 h-16 bg-accent/5 rounded-full blur-xl opacity-0 group-hover:opacity-100 transition-opacity" />
    </Card>
  );
}
