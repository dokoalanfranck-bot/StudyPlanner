import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Upload, Settings, Calendar, FileDown, BookOpen, Sparkles } from 'lucide-react';

export default function HomePage() {
  const { t } = useTranslation();
  const { user } = useAuth();

  const steps = [
    { icon: Upload, title: 'Upload PDF', desc: 'Importez votre emploi du temps de cours en PDF.' },
    { icon: Settings, title: 'Paramétrez', desc: 'Indiquez vos matières difficiles et vos préférences.' },
    { icon: Sparkles, title: 'Génération IA', desc: 'Recevez un emploi du temps d\'étude optimisé.' },
    { icon: Calendar, title: 'Visualisez', desc: 'Consultez votre planning sous forme de calendrier.' },
    { icon: FileDown, title: 'Exportez', desc: 'Exportez en PDF, Excel ou synchronisez votre calendrier.' },
  ];

  return (
    <div className="space-y-16">
      {/* Hero */}
      <section className="text-center py-16">
        <div className="flex justify-center mb-6">
          <div className="bg-primary-100 p-4 rounded-2xl">
            <BookOpen className="w-12 h-12 text-primary-600" />
          </div>
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-4">
          {t('app.title')}
        </h1>
        <p className="text-xl text-gray-500 max-w-2xl mx-auto mb-8">
          {t('app.subtitle')}
        </p>
        {!user ? (
          <div className="flex gap-4 justify-center">
            <Link to="/register" className="btn-primary text-lg px-8 py-3">
              {t('nav.register')}
            </Link>
            <Link to="/login" className="btn-secondary text-lg px-8 py-3">
              {t('nav.login')}
            </Link>
          </div>
        ) : (
          <Link to="/upload" className="btn-primary text-lg px-8 py-3">
            {t('nav.upload')}
          </Link>
        )}
      </section>

      {/* Steps */}
      <section className="max-w-5xl mx-auto">
        <h2 className="text-2xl font-bold text-center mb-10">Comment ça marche ?</h2>
        <div className="grid md:grid-cols-5 gap-6">
          {steps.map((step, i) => (
            <div key={i} className="text-center">
              <div className="bg-primary-50 w-14 h-14 rounded-xl flex items-center justify-center mx-auto mb-3">
                <step.icon className="w-7 h-7 text-primary-600" />
              </div>
              <h3 className="font-semibold mb-1">{step.title}</h3>
              <p className="text-sm text-gray-500">{step.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-4xl mx-auto">
        <h2 className="text-2xl font-bold mb-6 text-center">Fonctionnalités</h2>
        <div className="grid md:grid-cols-2 gap-6">
          {[
            'Extraction automatique depuis PDF',
            'Pondération IA par difficulté',
            'Respect de vos horaires et pauses',
            'Multiples variantes de planning',
            'Export PDF / Excel',
            'Interface multilingue FR/EN',
          ].map((feat, i) => (
            <div key={i} className="flex items-center gap-3 p-3 rounded-lg bg-gray-50">
              <div className="w-2 h-2 rounded-full bg-primary-500 flex-shrink-0" />
              <span className="text-gray-700">{feat}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
