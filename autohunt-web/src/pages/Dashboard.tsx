import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { jobsApi, applicationsApi } from '../api/client';
import { Card, ScoreBadge, Spinner, EmptyState, Badge } from '../components/ui';
import { 
  TrendingUp, 
  Briefcase, 
  CheckCircle, 
  Clock, 
  ArrowRight, 
  MapPin, 
  Globe
} from 'lucide-react';
import { Link } from 'react-router-dom';

export function Dashboard() {
  const { data: jobsQuery, isLoading: jobsLoading } = useQuery({
    queryKey: ['recentJobs'],
    queryFn: () => jobsApi.list({ limit: 5, status: 'new' }),
  });

  const { data: appsQuery } = useQuery({
    queryKey: ['recentApps'],
    queryFn: () => applicationsApi.list({ limit: 5 }),
  });

  const jobs = jobsQuery?.data.items || [];
  const apps = appsQuery?.data.items || [];
  const totalJobs = jobsQuery?.data.total || 0;

  return (
    <div className="p-8 space-y-8 animate-fade">
      <header>
        <h1 className="text-3xl font-bold">Resumo do Dia</h1>
        <p className="text-muted">Bem-vindo de volta! Aqui está o que aconteceu enquanto você estava fora.</p>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard 
          label="Vagas Novas" 
          value={totalJobs} 
          sub="+12 hoje" 
          icon={<Briefcase className="text-accent" />} 
          trend="+8%"
        />
        <StatCard 
          label="Candidaturas" 
          value={apps.length} 
          sub="últimos 7 dias" 
          icon={<CheckCircle className="text-success" />} 
          trend="+2"
        />
        <StatCard 
          label="Score Médio" 
          value="82%" 
          sub="das novas vagas" 
          icon={<TrendingUp className="text-warning" />} 
          trend="+5%"
        />
        <StatCard 
          label="Atividade" 
          value="Alta" 
          sub="3 scrapers ativos" 
          icon={<Clock className="text-muted" />} 
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold">Novas Oportunidades</h2>
            <Link to="/jobs" className="text-sm text-accent hover:underline flex items-center gap-1">
              Ver todas <ArrowRight size={14} />
            </Link>
          </div>

          <Card className="divide-y divide-white/5">
            {jobsLoading ? (
              <div className="p-12 flex justify-center"><Spinner size={32} /></div>
            ) : jobs.length > 0 ? (
              jobs.map(jobItem => (
                <Link key={jobItem.id} to={`/jobs/${jobItem.id}`} className="block p-4 hover:bg-white/5 transition-colors group">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded bg-elevated flex items-center justify-center font-bold text-accent">
                        {jobItem.company.substring(0, 2).toUpperCase()}
                      </div>
                      <div>
                        <p className="font-semibold group-hover:text-accent transition-colors">{jobItem.title}</p>
                        <div className="flex items-center gap-3 mt-1">
                          <span className="text-xs text-muted flex items-center gap-1"><MapPin size={12} /> {jobItem.company}</span>
                          <span className="text-xs text-muted flex items-center gap-1">
                            {jobItem.remote ? <><Globe size={12} /> Remoto</> : 'Híbrido'}
                          </span>
                          <Badge variant="outline" className="text-[10px] py-0">{jobItem.source.toUpperCase()}</Badge>
                        </div>
                      </div>
                    </div>
                    <ScoreBadge score={jobItem.score} />
                  </div>
                </Link>
              ))
            ) : (
              <EmptyState title="Nenhuma vaga nova" description="Tente disparar os scrapers manualmente." />
            )}
          </Card>
        </div>

        <div className="space-y-6">
          <h2 className="text-xl font-bold">Últimas Candidaturas</h2>
          <Card className="divide-y divide-white/5">
            {apps.length > 0 ? (
              apps.map(appItem => (
                <div key={appItem.id} className="p-4 flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium">{appItem.job_title || 'Engenheiro de Software'}</p>
                    <p className="text-xs text-muted mt-1">{appItem.company || 'Acme Corp'}</p>
                  </div>
                  <Badge variant={appItem.status === 'applied' ? 'success' : 'danger'} className="text-[10px] uppercase">
                    {appItem.status}
                  </Badge>
                </div>
              ))
            ) : (
              <EmptyState title="Nada ainda" description="Suas candidaturas aparecerão aqui." />
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, sub, icon, trend }: { label: string; value: string | number; sub: string; icon: React.ReactNode; trend?: string }) {
  return (
    <Card className="p-6 relative overflow-hidden group">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-muted">{label}</p>
          <p className="text-2xl font-bold mt-1 tracking-tight">{value}</p>
          <div className="flex items-center gap-2 mt-2">
            {trend && <span className="text-xs text-success font-medium">{trend}</span>}
            <span className="text-xs text-muted">{sub}</span>
          </div>
        </div>
        <div className="p-3 bg-white/5 rounded-xl group-hover:bg-white/10 transition-colors">
          {icon}
        </div>
      </div>
      <div className="absolute -bottom-6 -right-6 w-24 h-24 bg-accent/5 rounded-full blur-2xl group-hover:bg-accent/10 transition-colors" />
    </Card>
  );
}
