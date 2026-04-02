import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { applicationsApi } from '../api/client';
import { 
  Card, 
  Badge, 
  Spinner, 
  EmptyState
} from '../components/ui';
import { 
  ChevronDown, 
  ChevronUp, 
  Calendar, 
  Building2, 
  FileText, 
  Mail, 
  CheckSquare, 
  Copy,
  AlertCircle
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';

export function Applications() {
  const { data: appsQuery, isLoading } = useQuery({
    queryKey: ['applications'],
    queryFn: () => applicationsApi.list({ limit: 50 }),
  });

  const apps = appsQuery?.data.items || [];

  return (
    <div className="p-8 space-y-8 animate-fade">
      <header>
        <h1 className="text-3xl font-bold">Audit Trail</h1>
        <p className="text-muted">Histórico detalhado de todas as candidaturas enviadas pelo sistema.</p>
      </header>

      <div className="max-w-6xl mx-auto">
        {isLoading ? (
          <div className="flex flex-col items-center justify-center py-24 gap-4">
            <Spinner size={40} />
            <p className="text-muted">Carregando histórico...</p>
          </div>
        ) : apps.length > 0 ? (
          <div className="space-y-4">
            {apps.map(appItem => (
              <ApplicationRow key={appItem.id} app={appItem} />
            ))}
          </div>
        ) : (
          <EmptyState 
            title="Nenhuma candidatura ainda" 
            description="Quando você confirmar uma candidatura no editor, ela aparecerá aqui." 
          />
        )}
      </div>
    </div>
  );
}

function ApplicationRow({ app }: { app: any }) {
  const [expanded, setExpanded] = useState(false);
  const { data: detailQuery, isLoading: detailLoading } = useQuery({
    queryKey: ['application', app.id],
    queryFn: () => applicationsApi.get(app.id),
    enabled: expanded,
  });

  const detail = detailQuery?.data;

  return (
    <Card className={`overflow-hidden transition-all ${expanded ? 'ring-1 ring-accent' : ''}`}>
      <div 
        className="p-5 flex items-center justify-between cursor-pointer hover:bg-white/5 transition-colors" 
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-6">
          <div className="text-xs text-muted font-bold uppercase tracking-wider flex items-center gap-1">
            <Calendar size={14} /> {new Date(app.applied_at).toLocaleDateString()}
          </div>
          <div>
            <p className="font-bold text-primary">{app.job_title || 'Engenheiro de Software'}</p>
            <p className="text-xs text-muted mt-0.5 flex items-center gap-1"><Building2 size={12} /> {app.company || 'Empresa Confidencial'}</p>
          </div>
        </div>
        
        <div className="flex items-center gap-4">
          <Badge variant="outline" className="uppercase text-[9px] tracking-widest">{app.portal}</Badge>
          <Badge variant={app.status === 'applied' ? 'success' : 'danger'} className="uppercase">
            {app.status === 'applied' ? 'Enviado' : app.status}
          </Badge>
          {expanded ? <ChevronUp size={20} className="text-muted" /> : <ChevronDown size={20} className="text-muted" />}
        </div>
      </div>

      {expanded && (
        <div className="px-5 pb-5 border-t border-white/5 bg-surface/30 animate-slide">
          {detailLoading ? (
            <div className="py-12 flex justify-center"><Spinner size={24} /></div>
          ) : detail ? (
            <div className="pt-6 grid grid-cols-1 md:grid-cols-3 gap-6">
              
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-muted uppercase flex items-center gap-2"><FileText size={14} /> Currículo Enviado</h4>
                  <CopyButton text={detail.cv_text_used} />
                </div>
                <div className="bg-base border border-white/5 rounded-lg p-4 h-64 overflow-auto text-[11px] prose prose-invert max-w-none">
                  <ReactMarkdown>{detail.cv_text_used}</ReactMarkdown>
                </div>
              </div>

              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-muted uppercase flex items-center gap-2"><Mail size={14} /> Carta Enviada</h4>
                  <CopyButton text={detail.cover_letter_used} />
                </div>
                <div className="bg-base border border-white/5 rounded-lg p-4 h-64 overflow-auto text-[11px] font-serif italic text-secondary leading-relaxed">
                  {detail.cover_letter_used || "Nenhuma carta foi enviada."}
                </div>
              </div>

              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-muted uppercase flex items-center gap-2"><CheckSquare size={14} /> Campos Preenchidos</h4>
                </div>
                <div className="bg-base border border-white/5 rounded-lg p-4 h-64 overflow-auto space-y-3">
                  {Object.entries(detail.fields_filled || {}).map(([k, v]) => (
                    <div key={k} className="space-y-1">
                      <p className="text-[10px] font-bold text-muted uppercase tracking-tight">{k}</p>
                      <p className="text-xs text-primary bg-white/5 p-2 rounded border border-white/5">{v as string}</p>
                    </div>
                  ))}
                  {Object.keys(detail.fields_filled || {}).length === 0 && (
                    <p className="text-xs text-muted italic">Nenhum campo específico registrado.</p>
                  )}
                </div>
              </div>

            </div>
          ) : (
            <div className="py-12 flex flex-col items-center gap-2 text-danger">
              <AlertCircle size={24} />
              <p className="text-xs">Erro ao carregar detalhes da auditoria.</p>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <button 
      onClick={copy} 
      className={`text-[10px] flex items-center gap-1 transition-colors ${copied ? 'text-success' : 'text-muted hover:text-accent'}`}
    >
      {copied ? <><CheckSquare size={10} /> Copiado</> : <><Copy size={10} /> Copiar</>}
    </button>
  );
}
