import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { getSchedules, generatePlan, getPlans, deletePlan } from '../api';
import toast from 'react-hot-toast';
import { Sparkles, Trash2, Eye, Clock } from 'lucide-react';

export default function GeneratePage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [schedules, setSchedules] = useState([]);
  const [plans, setPlans] = useState([]);
  const [selectedSchedule, setSelectedSchedule] = useState('');
  const [variant, setVariant] = useState(1);
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getSchedules(), getPlans()])
      .then(([schRes, plRes]) => {
        setSchedules(schRes.data);
        setPlans(plRes.data);
        // Auto-select the first schedule that has courses
        const withCourses = schRes.data.filter((s) => s.courses && s.courses.length > 0);
        if (withCourses.length > 0) {
          setSelectedSchedule(withCourses[0].id);
        } else if (schRes.data.length > 0) {
          setSelectedSchedule(schRes.data[0].id);
        }
      })
      .finally(() => setLoading(false));
  }, []);

  const selectedSch = schedules.find((s) => s.id === selectedSchedule);
  const hasCourses = selectedSch && selectedSch.courses && selectedSch.courses.length > 0;

  const handleGenerate = async () => {
    if (!selectedSchedule || !hasCourses) return;
    setGenerating(true);
    try {
      const res = await generatePlan({ schedule_id: selectedSchedule, variant });
      setPlans((prev) => [res.data, ...prev]);
      toast.success('Planning généré !');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erreur de génération');
    } finally {
      setGenerating(false);
    }
  };

  const handleDelete = async (planId) => {
    try {
      await deletePlan(planId);
      setPlans((prev) => prev.filter((p) => p.id !== planId));
      toast.success('Planning supprimé');
    } catch {
      toast.error('Erreur');
    }
  };

  if (loading) return <div className="text-center py-16 text-gray-400">Chargement...</div>;

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <Sparkles className="w-6 h-6 text-primary-600" />
        {t('generate.title')}
      </h1>

      {/* Generate form */}
      <div className="card space-y-4">
        {schedules.length === 0 ? (
          <p className="text-gray-500">
            Aucun emploi du temps importé.{' '}
            <button onClick={() => navigate('/upload')} className="text-primary-600 underline">
              Importer un PDF
            </button>
          </p>
        ) : (
          <>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('generate.selectSchedule')}
              </label>
              <select
                className="input-field"
                value={selectedSchedule}
                onChange={(e) => setSelectedSchedule(e.target.value)}
              >
                {schedules.map((s) => (
                  <option key={s.id} value={s.id} disabled={!s.courses || s.courses.length === 0}>
                    {s.original_filename} ({s.courses?.length || 0} cours){(!s.courses || s.courses.length === 0) ? ' — vide' : ''}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('generate.variant')}
              </label>
              <div className="flex gap-2">
                {[1, 2, 3, 4, 5].map((v) => (
                  <button
                    key={v}
                    type="button"
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      variant === v
                        ? 'bg-primary-600 text-white'
                        : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                    }`}
                    onClick={() => setVariant(v)}
                  >
                    {v}
                  </button>
                ))}
              </div>
            </div>

            {!hasCourses && selectedSchedule && (
              <p className="text-amber-600 text-sm bg-amber-50 px-3 py-2 rounded-lg">
                Cet emploi du temps ne contient aucun cours extrait. Veuillez re-importer votre PDF.
              </p>
            )}

            <button
              onClick={handleGenerate}
              className="btn-primary flex items-center gap-2"
              disabled={generating || !hasCourses}
            >
              <Sparkles className="w-4 h-4" />
              {generating ? t('generate.generating') : t('generate.generateBtn')}
            </button>
          </>
        )}
      </div>

      {/* Plans list */}
      {plans.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-lg font-semibold">{t('nav.myPlans')}</h2>
          {plans.map((plan) => (
            <div key={plan.id} className="card flex items-center justify-between">
              <div>
                <h3 className="font-medium">{plan.name}</h3>
                <div className="flex items-center gap-2 text-sm text-gray-500 mt-1">
                  <Clock className="w-3.5 h-3.5" />
                  {new Date(plan.created_at).toLocaleDateString()}
                  <span className="badge-study">
                    {plan.plan_data.filter((s) => s.slot_type === 'study').length} sessions
                  </span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => navigate(`/calendar/${plan.id}`)}
                  className="btn-secondary text-sm flex items-center gap-1"
                >
                  <Eye className="w-4 h-4" /> {t('nav.calendar')}
                </button>
                <button
                  onClick={() => handleDelete(plan.id)}
                  className="p-2 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
