import { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { configApi, scraperApi, type UserProfile } from '../api/client';
import { 
  Card, 
  Button, 
  Input, 
  Textarea, 
  TagInput, 
  Spinner, 
  Badge
} from '../components/ui';
import { 
  User, 
  FileText, 
  Heart, 
  Ban,
  CheckSquare,
  Save,
  RefreshCw
} from 'lucide-react';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const [profile, setProfile] = useState<UserProfile | null>(null);

  const { data: profileQuery, isLoading } = useQuery({
    queryKey: ['profile'],
    queryFn: () => configApi.getProfile(),
  });

  const { data: scraperStatusQuery } = useQuery({
    queryKey: ['scraperStatus'],
    queryFn: () => scraperApi.status(),
  });

  useEffect(() => {
    if (profileQuery?.data) {
      setProfile(profileQuery.data);
    }
  }, [profileQuery]);

  const updateMutation = useMutation({
    mutationFn: (data: UserProfile) => configApi.updateProfile(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profile'] });
      alert('Perfil atualizado com sucesso!');
    },
  });

  if (isLoading || !profile) return <div className="flex items-center justify-center h-screen"><Spinner size={40} /></div>;

  return (
    <div className="p-8 space-y-8 animate-fade max-w-5xl mx-auto">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Configurações</h1>
          <p className="text-muted">Gerencie seu perfil, currículo base e preferências do motor AI.</p>
        </div>
        <Button 
          loading={updateMutation.isPending} 
          onClick={() => profile && updateMutation.mutate(profile)}
          className="px-8 shadow-lg shadow-accent/20"
        >
          <Save size={18} /> Salvar Tudo
        </Button>
      </header>

      <div className="grid grid-cols-1 gap-8">
        
        {/* --- PERFIL --- */}
        <section className="space-y-4">
          <h2 className="text-lg font-bold flex items-center gap-2"><User size={20} className="text-accent" /> Informações do Candidato</h2>
          <Card className="p-6 grid grid-cols-2 gap-4">
            <Input 
              label="Nome Completo" 
              value={profile.name} 
              onChange={e => setProfile({ ...profile, name: e.target.value })} 
            />
            <Input 
              label="E-mail" 
              value={profile.email} 
              onChange={e => setProfile({ ...profile, email: e.target.value })} 
            />
            <Input 
              label="Telefone" 
              value={profile.phone} 
              onChange={e => setProfile({ ...profile, phone: e.target.value })} 
            />
            <Input 
              label="LinkedIn URL" 
              value={profile.linkedin_url} 
              onChange={e => setProfile({ ...profile, linkedin_url: e.target.value })} 
            />
          </Card>
        </section>

        {/* --- CURRÍCULO BASE --- */}
        <section className="space-y-4">
          <h2 className="text-lg font-bold flex items-center gap-2"><FileText size={20} className="text-accent" /> Currículo Principal</h2>
          <Card className="p-6 space-y-4">
            <div className="flex items-center justify-between">
              <p className="text-xs text-muted uppercase tracking-widest font-bold">Resumo Profissional / Base CV</p>
              <Badge variant="outline">{profile.resume_text.length} caracteres</Badge>
            </div>
            <Textarea 
              value={profile.resume_text} 
              onChange={e => setProfile({ ...profile, resume_text: e.target.value })} 
              rows={15} 
              className="font-mono text-xs leading-relaxed" 
              placeholder="Cole seu currículo aqui..." 
            />
            <p className="text-[10px] text-muted italic">Este texto será usado como base única para que o LLM adapte seu perfil para cada vaga.</p>
          </Card>
        </section>

        {/* --- CRITÉRIOS --- */}
        <section className="space-y-4">
          <h2 className="text-lg font-bold flex items-center gap-2"><Heart size={20} className="text-accent" /> Filtros e Preferências</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <Card className="p-6 space-y-4">
              <p className="text-xs font-bold text-success uppercase tracking-widest flex items-center gap-2">
                <CheckSquare size={14} /> Must-Haves
              </p>
              <TagInput 
                tags={profile.must_haves} 
                onChange={t => setProfile({ ...profile, must_haves: t })} 
                placeholder="Ex: Remoto, Python, AWS" 
              />
            </Card>
            <Card className="p-6 space-y-4">
              <p className="text-xs font-bold text-danger uppercase tracking-widest flex items-center gap-2">
                <Ban size={14} /> Deal-Breakers
              </p>
              <TagInput 
                tags={profile.deal_breakers} 
                onChange={t => setProfile({ ...profile, deal_breakers: t })} 
                placeholder="Ex: Presencial, PHP, Vaga PJ" 
              />
            </Card>
          </div>
        </section>

        {/* --- SCRAPERS --- */}
        <section className="space-y-4">
          <h2 className="text-lg font-bold flex items-center gap-2"><RefreshCw size={20} className="text-accent" /> Status dos Scrapers</h2>
          <Card className="divide-y divide-white/5 overflow-hidden">
            {scraperStatusQuery?.data.scrapers.map(s => (
              <div key={s.source} className="p-4 flex items-center justify-between hover:bg-white/5 transition-colors">
                <div className="flex items-center gap-4">
                  <div className={`w-2 h-2 rounded-full ${s.health === 'ok' ? 'bg-success' : 'bg-danger'}`} />
                  <div>
                    <p className="text-sm font-bold tracking-tight">{s.display_name}</p>
                    <p className="text-[10px] text-muted mt-0.5">Última execução: {s.last_run || 'Nunca'}</p>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <Badge variant="outline" className="text-[10px] font-mono">{s.jobs_found_last_run} vagas</Badge>
                  <Button size="sm" variant="ghost" className="text-[10px]">Configurar</Button>
                </div>
              </div>
            ))}
          </Card>
        </section>

      </div>
    </div>
  );
}
