import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { configApi, scraperApi } from '../api/client';
import { Button, Card, Input, Textarea, TagInput } from '../components/ui';
import { CheckCircle2, User, FileText, Settings as GhostSettings } from 'lucide-react';

export function SetupWizard() {
  const [step, setStep] = useState(1);
  const navigate = useNavigate();

  const [profile, setProfile] = useState({
    name: '',
    email: '',
    phone: '',
    linkedin_url: '',
    portfolio_url: '',
    target_salary: 'A combinar',
    resume_text: '',
    must_haves: [] as string[],
    deal_breakers: [] as string[],
  });

  const updateMutation = useMutation({
    mutationFn: (data: any) => configApi.updateProfile(data),
    onSuccess: () => {
      scraperApi.trigger('gupy', 'python backend');
      navigate('/dashboard');
    },
  });

  const next = () => setStep(s => s + 1);
  const back = () => setStep(s => s - 1);

  return (
    <div className="flex flex-col items-center justify-center min-h-[80vh] p-6 animate-fade">
      <div className="w-full max-w-2xl">
        <div className="flex items-center justify-between mb-12">
          <StepIndicator current={step} target={1} label="Perfil" icon={<User size={16} />} />
          <div className="h-px flex-1 bg-border mx-4" />
          <StepIndicator current={step} target={2} label="Currículo" icon={<FileText size={16} />} />
          <div className="h-px flex-1 bg-border mx-4" />
          <StepIndicator current={step} target={3} label="Preferências" icon={<GhostSettings size={16} />} />
        </div>

        <Card className="p-8 shadow-2xl">
          {step === 1 && (
            <div className="space-y-6 animate-slide">
              <h2 className="text-2xl font-bold">Informações Básicas</h2>
              <p className="text-muted text-sm">Como você deseja ser identificado pelos recrutadores?</p>
              
              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="Nome Completo"
                  value={profile.name}
                  onChange={e => setProfile({ ...profile, name: e.target.value })}
                  placeholder="Seu nome"
                />
                <Input
                  label="E-mail"
                  value={profile.email}
                  onChange={e => setProfile({ ...profile, email: e.target.value })}
                  placeholder="seu@email.com"
                />
                <Input
                  label="Telefone"
                  value={profile.phone}
                  onChange={e => setProfile({ ...profile, phone: e.target.value })}
                  placeholder="+55 11 99999-9999"
                />
                <Input
                  label="LinkedIn URL"
                  value={profile.linkedin_url}
                  onChange={e => setProfile({ ...profile, linkedin_url: e.target.value })}
                  placeholder="https://linkedin.com/in/..."
                />
              </div>
              <Button onClick={next} disabled={!profile.name || !profile.email} className="w-full mt-4">Próximo</Button>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-6 animate-slide">
              <h2 className="text-2xl font-bold">Seu Currículo Base</h2>
              <p className="text-muted text-sm">Cole aqui o texto completo do seu currículo. Ele será usado como base para as adaptações por inteligência artificial.</p>
              
              <Textarea
                label="Conteúdo do Currículo"
                value={profile.resume_text}
                onChange={e => setProfile({ ...profile, resume_text: e.target.value })}
                placeholder="Cole seu currículo aqui..."
                rows={12}
              />
              <div className="flex gap-3 mt-4">
                <Button variant="ghost" onClick={back} className="flex-1">Voltar</Button>
                <Button onClick={next} disabled={!profile.resume_text} className="flex-1">Próximo</Button>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-6 animate-slide">
              <h2 className="text-2xl font-bold">Preferências de Carreira</h2>
              <p className="text-muted text-sm">Quais são suas prioridades e o que você não aceita de jeito nenhum?</p>
              
              <div className="space-y-4">
                <TagInput
                  label="Must-Haves (Obrigatório)"
                  tags={profile.must_haves}
                  onChange={t => setProfile({ ...profile, must_haves: t })}
                  placeholder="Ex: Remoto, Python, Inglês..."
                />
                <TagInput
                  label="Deal-Breakers (Não aceito)"
                  tags={profile.deal_breakers}
                  onChange={t => setProfile({ ...profile, deal_breakers: t })}
                  placeholder="Ex: Presencial, PHP, Java..."
                />
                <Input
                  label="Pretensão Salarial"
                  value={profile.target_salary}
                  onChange={e => setProfile({ ...profile, target_salary: e.target.value })}
                  placeholder="R$ 15.000 ou A combinar"
                />
              </div>
              <div className="flex gap-3 mt-4">
                <Button variant="ghost" onClick={back} className="flex-1">Voltar</Button>
                <Button
                  loading={updateMutation.isPending}
                  onClick={() => updateMutation.mutate(profile)}
                  className="flex-1"
                >
                  Concluir Setup
                </Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function StepIndicator({ current, target, label, icon }: { current: number; target: number; label: string; icon: React.ReactNode }) {
  const active = current === target;
  const done = current > target;

  return (
    <div className={`flex items-center gap-2 transition-opacity ${active ? 'opacity-100' : 'opacity-40'}`}>
      <div className={`
        w-8 h-8 rounded-full flex items-center justify-center transition-colors
        ${active ? 'bg-accent text-white shadow-lg shadow-accent/30' : (done ? 'bg-success text-white' : 'bg-elevated text-muted')}
      `}>
        {done ? <CheckCircle2 size={16} /> : icon}
      </div>
      <span className={`text-sm font-semibold ${active ? 'text-primary' : 'text-muted'}`}>{label}</span>
    </div>
  );
}
