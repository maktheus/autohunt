import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import { prefillApi } from '../api/client';
import { Button, Spinner, Badge, Input, EmptyState } from '../components/ui';
import { 
  FileText, 
  Mail, 
  ListChecks, 
  ArrowLeft, 
  Save, 
  ExternalLink, 
  AlertTriangle, 
  Clock
} from 'lucide-react';
import CodeMirror from '@uiw/react-codemirror';
import { markdown } from '@codemirror/lang-markdown';
import { vscodeDark } from '@uiw/codemirror-theme-vscode';
import ReactMarkdown from 'react-markdown';
import './PrefillEditor.css';

export function PrefillEditor() {
  const { draftId } = useParams<{ draftId: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'cv' | 'cover' | 'fields'>('cv');
  const [localDraft, setLocalDraft] = useState<any>(null);
  const [isAutoSaving, setIsAutoSaving] = useState(false);

  const { data: draftQuery, isLoading } = useQuery({
    queryKey: ['draft', draftId],
    queryFn: () => prefillApi.get(draftId!),
    enabled: !!draftId,
  });

  useEffect(() => {
    if (draftQuery?.data) {
      setLocalDraft(draftQuery.data);
    }
  }, [draftQuery]);

  const updateMutation = useMutation({
    mutationFn: (data: any) => prefillApi.update(draftId!, data),
    onSuccess: () => {
      setIsAutoSaving(false);
    },
  });

  const confirmMutation = useMutation({
    mutationFn: () => prefillApi.confirm(draftId!),
    onSuccess: () => {
      navigate('/applications');
    },
  });

  const triggerAutoSave = (updates: any) => {
    setIsAutoSaving(true);
    const newDraft = { ...localDraft, ...updates };
    setLocalDraft(newDraft);
    updateMutation.mutate(updates);
  };

  if (isLoading) return <div className="flex items-center justify-center h-screen"><Spinner size={40} /></div>;
  if (!localDraft) return <EmptyState title="Draft não encontrado" />;

  return (
    <div className="h-screen flex flex-col animate-fade bg-base">
      <header className="prefill-header bg-surface/50 backdrop-blur">
        <div className="flex items-center gap-8 h-full">
          <Button variant="ghost" size="sm" onClick={() => navigate(-1)}><ArrowLeft size={18} /></Button>
          <div className="prefill-tabs">
            <Tab 
              active={activeTab === 'cv'} 
              onClick={() => setActiveTab('cv')} 
              icon={<FileText size={16} />} 
              label="Currículo Adaptado" 
            />
            <Tab 
              active={activeTab === 'cover'} 
              onClick={() => setActiveTab('cover')} 
              icon={<Mail size={16} />} 
              label="Carta" 
            />
            <Tab 
              active={activeTab === 'fields'} 
              onClick={() => setActiveTab('fields')} 
              icon={<ListChecks size={16} />} 
              label="Vaga & Campos" 
            />
          </div>
        </div>

        <div className="flex items-center gap-4">
          {isAutoSaving && <div className="text-[10px] text-muted animate-pulse flex items-center gap-1"><Clock size={10} /> salvando...</div>}
          <div className="flex items-center gap-2 px-3 py-1 bg-warning/10 border border-warning/20 rounded-full text-warning uppercase tracking-widest text-[9px] font-bold">
            <AlertTriangle size={10} /> Expira em: {new Date(localDraft.expires_at).toLocaleTimeString()}
          </div>
        </div>
      </header>

      {localDraft.warnings?.length > 0 && (
        <div className="bg-warning/20 border-b border-warning/20 px-8 py-2 flex items-center gap-2 text-[11px] text-warning font-medium">
          <AlertTriangle size={14} /> <strong>Atenção:</strong> {localDraft.warnings.join(' • ')}
        </div>
      )}

      <div className="prefill-body">
        {activeTab === 'cv' && (
          <div className="editor-grid">
            <div className="editor-pane">
              <div className="pane-label">Editor Markdown</div>
              <div className="flex-1 overflow-hidden">
                <CodeMirror
                  value={localDraft.cv_text}
                  theme={vscodeDark}
                  height="100%"
                  extensions={[markdown()]}
                  onChange={(val) => triggerAutoSave({ cv_text: val })}
                />
              </div>
            </div>
            <div className="editor-pane">
              <div className="pane-label">Preview PDF</div>
              <div className="p-12 overflow-auto bg-white text-black shadow-inner min-h-full">
                <div className="max-w-[21cm] mx-auto prose prose-sm">
                  <ReactMarkdown>{localDraft.cv_text}</ReactMarkdown>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'cover' && (
          <div className="editor-grid">
            <div className="editor-pane">
              <div className="pane-label">Editor de Carta</div>
              <div className="flex-1 overflow-hidden">
                <CodeMirror
                  value={localDraft.cover_letter}
                  theme={vscodeDark}
                  height="100%"
                  onChange={(val) => triggerAutoSave({ cover_letter: val })}
                />
              </div>
            </div>
            <div className="editor-pane p-12 overflow-auto bg-slate-50 text-slate-800">
              <div className="max-w-xl mx-auto space-y-4 whitespace-pre-wrap font-serif italic text-lg leading-relaxed">
                {localDraft.cover_letter}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'fields' && (
          <div className="p-12 overflow-auto flex-1">
            <div className="max-w-2xl mx-auto space-y-8">
              <h2 className="text-xl font-bold border-b border-white/5 pb-4">Campos Detectados</h2>
              <div className="space-y-6">
                {Object.entries(localDraft.form_fields || {}).map(([key, val]) => (
                  <Input
                    key={key}
                    label={key}
                    value={val as string}
                    onChange={(e) => triggerAutoSave({
                      form_fields: { ...localDraft.form_fields, [key]: e.target.value }
                    })}
                  />
                ))}
                {Object.keys(localDraft.form_fields || {}).length === 0 && (
                  <EmptyState title="Nenhum campo detectado" description="O scraper não identificou campos específicos para este portal." />
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <footer className="prefill-footer">
        <div className="text-sm text-muted">
          Portal detectado: <Badge variant="outline" className="ml-2 uppercase">{localDraft.portal_detected}</Badge>
        </div>
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            onClick={() =>
              updateMutation.mutate({
                cv_text: localDraft.cv_text,
                cover_letter: localDraft.cover_letter,
                form_fields: localDraft.form_fields,
              })
            }
          >
            <Save size={16} /> Salvar Manualmente
          </Button>
          <Button 
            size="lg" 
            className="px-10" 
            onClick={() => confirmMutation.mutate()} 
            loading={confirmMutation.isPending}
          >
            Confirmar & Abrir Portal <ExternalLink size={18} className="ml-1" />
          </Button>
        </div>
      </footer>
    </div>
  );
}

function Tab({ active, onClick, icon, label }: { active: boolean; onClick: () => void; icon: React.ReactNode; label: string }) {
  return (
    <div
      onClick={onClick}
      className={`prefill-tab ${active ? 'prefill-tab-active' : ''}`}
    >
      {icon}
      <span>{label}</span>
    </div>
  );
}
