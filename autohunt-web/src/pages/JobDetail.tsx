import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import { jobsApi } from '../api/client';
import { 
  Card, 
  Badge, 
  ScoreBadge, 
  Button, 
  Spinner, 
  EmptyState
} from '../components/ui';
import { 
  ArrowLeft, 
  Globe, 
  MapPin, 
  Calendar, 
  Building2, 
  CheckCircle2, 
  XCircle, 
  Sparkles, 
  Zap, 
  FileEdit
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';

export function JobDetailView() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const { data: jobQuery, isLoading } = useQuery({
    queryKey: ['job', id],
    queryFn: () => jobsApi.get(id!),
    enabled: !!id,
  });

  const prefillMutation = useMutation({
    mutationFn: () => jobsApi.createPrefill(id!),
    onSuccess: (res) => {
      navigate(`/prefill/${res.data.id}`);
    },
  });

  const rejectMutation = useMutation({
    mutationFn: () => jobsApi.updateStatus(id!, 'rejected'),
    onSuccess: () => navigate('/jobs'),
  });

  if (isLoading) return <div className="flex items-center justify-center h-screen"><Spinner size={40} /></div>;
  if (!jobQuery) return <EmptyState title="Vaga não encontrada" />;

  const job = jobQuery.data;

  return (
    <div className="h-screen flex flex-col animate-fade">
      <header className="p-6 border-b border-white/5 flex items-center justify-between bg-surface/50 backdrop-blur sticky top-0 z-10">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="sm" onClick={() => navigate(-1)}><ArrowLeft size={18} /></Button>
          <div>
            <h1 className="text-xl font-bold leading-none">{job.title}</h1>
            <p className="text-xs text-muted mt-1 flex items-center gap-2">
              <Building2 size={12} /> {job.company} • 
              <Calendar size={12} /> Postado em {new Date(job.created_at).toLocaleDateString()}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <Button 
            variant="ghost" 
            className="text-danger border-danger/20 hover:bg-danger/10" 
            onClick={() => rejectMutation.mutate()} 
            loading={rejectMutation.isPending}
          >
            <XCircle size={16} /> Rejeitar
          </Button>
          <Button 
            loading={prefillMutation.isPending} 
            onClick={() => prefillMutation.mutate()}
          >
            <Zap size={16} /> Gerar Candidatura
          </Button>
        </div>
      </header>

      <div className="flex-1 overflow-auto p-8 bg-base">
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          <div className="lg:col-span-2 space-y-8">
            <Card className="p-8">
              <h2 className="text-lg font-bold mb-6 flex items-center gap-2">
                <FileEdit size={20} className="text-accent" /> Descrição da Vaga
              </h2>
              <div className="prose prose-invert prose-sm max-w-none text-secondary leading-relaxed">
                <ReactMarkdown>{job.description}</ReactMarkdown>
              </div>
            </Card>
          </div>

          <aside className="space-y-6">
            <Card className="p-6 border-accent/20 bg-accent/5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-bold flex items-center gap-2"><Sparkles size={18} className="text-accent" /> Análise AI</h2>
                <ScoreBadge score={job.score} />
              </div>
              
              <div className="space-y-6">
                <div>
                  <p className="text-xs font-bold text-muted uppercase tracking-widest mb-3">Matched Keywords</p>
                  <div className="flex flex-wrap gap-2">
                    {job.ai_keywords_matched?.map(k => (
                      <Badge key={k} variant="success" className="text-[10px]">{k}</Badge>
                    )) || <span className="text-xs text-muted">Nenhuma detectada</span>}
                  </div>
                </div>

                <div>
                  <p className="text-xs font-bold text-muted uppercase tracking-widest mb-3">Missing Keywords</p>
                  <div className="flex flex-wrap gap-2">
                    {job.ai_keywords_missing?.map(k => (
                      <Badge key={k} variant="danger" className="text-[10px]">{k}</Badge>
                    )) || <span className="text-xs text-muted">—</span>}
                  </div>
                </div>

                <div className="pt-4 border-t border-white/5">
                  <p className="text-xs font-bold text-success uppercase tracking-widest mb-2">Pontos Fortes</p>
                  <ul className="space-y-2">
                    {job.ai_pros?.map(p => (
                      <li key={p} className="text-xs text-secondary flex items-start gap-2">
                        <CheckCircle2 size={12} className="text-success mt-0.5 shrink-0" /> {p}
                      </li>
                    )) || <li className="text-xs text-muted">Aguardando análise...</li>}
                  </ul>
                </div>

                <div className="pt-4 border-t border-white/5">
                  <p className="text-xs font-bold text-danger uppercase tracking-widest mb-2">Gaps detectados</p>
                  <ul className="space-y-2">
                    {job.ai_cons?.map(c => (
                      <li key={c} className="text-xs text-secondary flex items-start gap-2">
                        <XCircle size={12} className="text-danger mt-0.5 shrink-0" /> {c}
                      </li>
                    )) || <li className="text-xs text-muted">—</li>}
                  </ul>
                </div>

                {job.ai_reasoning && (
                  <div className="pt-4 border-t border-white/5">
                    <p className="text-xs font-bold text-muted uppercase tracking-widest mb-2">Justificativa</p>
                    <p className="text-xs text-muted leading-relaxed italic">"{job.ai_reasoning}"</p>
                  </div>
                )}
              </div>
            </Card>

            <Card className="p-6 space-y-4">
              <h2 className="font-bold">Detalhes</h2>
              <div className="space-y-3">
                <DetailRow icon={<Globe size={14} />} label="Remoto" value={job.remote ? 'Sim' : 'Não'} />
                <DetailRow icon={<MapPin size={14} />} label="Local" value={job.location || 'Brasil'} />
                <DetailRow icon={<Building2 size={14} />} label="Senioridade" value={job.seniority || 'Não informada'} />
                <DetailRow icon={<Zap size={14} />} label="Fonte" value={job.source.toUpperCase()} />
              </div>
            </Card>
          </aside>
        </div>
      </div>
    </div>
  );
}

function DetailRow({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2 text-xs text-muted">{icon} {label}</div>
      <div className="text-xs font-medium text-secondary">{value}</div>
    </div>
  );
}
